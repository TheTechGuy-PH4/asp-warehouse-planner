"""Independent simultaneous-action simulator: never imports the ASP encoding."""

from collections import Counter, defaultdict
from dataclasses import dataclass
from .domain import Action, InputError


class PlanViolation(ValueError):
    def __init__(self, rule, step, message):
        super().__init__(f"Step {step}: {message}")
        self.rule, self.step, self.detail = rule, step, message


def validate(instance, actions, require_complete=True, max_steps=10000):
    actions = tuple(actions)
    if any(not isinstance(a, Action) for a in actions):
        raise InputError("Expected Action objects.")
    horizon = max((a.step for a in actions), default=0)
    if horizon > max_steps:
        raise InputError("Replay horizon exceeds the configured safety limit.")
    grouped = defaultdict(list)
    for a in actions:
        grouped[a.step].append(a)
    robots = dict(instance.robots)
    shelves = dict(instance.shelves)
    stock = dict(instance.stock)
    remaining = dict(instance.demand)
    carrying = {}
    frames = []

    def fail(rule, t, detail):
        raise PlanViolation(rule, t, detail)

    def frame(t, step_actions):
        return {
            "step": t,
            "robots": [
                {"id": r, "x": p[0], "y": p[1], "shelf": carrying.get(r)}
                for r, p in sorted(robots.items())
            ],
            "shelves": [
                {"id": s, "x": p[0], "y": p[1]} for s, p in sorted(shelves.items())
            ],
            "stock": [
                {"product": p, "shelf": s, "units": q}
                for (p, s), q in sorted(stock.items())
            ],
            "remaining": [
                {"order": o, "product": p, "units": q}
                for (o, p), q in sorted(remaining.items())
            ],
            "actions": [a.asp() for a in step_actions],
        }

    frames.append(frame(0, []))
    for t in range(1, horizon + 1):
        step_actions = grouped[t]
        if any(n > 1 for n in Counter(a.robot for a in step_actions).values()):
            fail("one_action_per_robot", t, "A robot performs more than one action.")
        nxt = dict(robots)
        next_shelves = dict(shelves)
        next_carry = dict(carrying)
        withdrawn = defaultdict(int)
        fulfilled = defaultdict(int)
        for a in step_actions:
            if a.robot not in robots:
                fail("known_robot", t, f"Unknown robot {a.robot}.")
            r = a.robot
            pos = robots[r]
            if a.kind == "move":
                dx, dy = a.args
                if abs(dx) + abs(dy) != 1:
                    fail("cardinal_move", t, "Moves must be one cardinal grid cell.")
                target = (pos[0] + dx, pos[1] + dy)
                if target not in instance.cells:
                    fail("grid_bounds", t, "A robot moves off the grid.")
                nxt[r] = target
            elif a.kind == "pickup":
                if r in carrying:
                    fail("pickup_empty_robot", t, "Robot already carries a shelf.")
                available = [
                    s
                    for s, p in shelves.items()
                    if p == pos and s not in carrying.values()
                ]
                if len(available) != 1:
                    fail(
                        "pickup_colocation",
                        t,
                        "Pickup needs a stationary shelf at the robot's cell.",
                    )
                next_carry[r] = available[0]
            elif a.kind == "putdown":
                if r not in carrying:
                    fail("putdown_loaded_robot", t, "Robot has no shelf to put down.")
                if pos in instance.highways:
                    fail(
                        "highway_putdown", t, "A shelf cannot be put down on a highway."
                    )
                del next_carry[r]
            elif a.kind == "deliver":
                order, product, units = a.args
                if (order, product) not in remaining:
                    fail("ordered_product", t, "Delivery is not an order line.")
                if pos != instance.stations[instance.order_station[order]]:
                    fail(
                        "delivery_station",
                        t,
                        "Delivery is not at the order's assigned station.",
                    )
                if r not in carrying:
                    fail("delivery_loaded_robot", t, "Delivery needs a carried shelf.")
                shelf = carrying[r]
                withdrawn[product, shelf] += units
                fulfilled[order, product] += units
        for r, s in carrying.items():
            next_shelves[s] = nxt[r]
        if len(set(nxt.values())) != len(nxt):
            fail("robot_collision", t, "Two robots occupy the same destination cell.")
        ids = sorted(robots)
        for i, r1 in enumerate(ids):
            for r2 in ids[i + 1 :]:
                if robots[r1] == nxt[r2] and robots[r2] == nxt[r1]:
                    fail("head_on_swap", t, "Robots exchange cells in one step.")
        if len(set(next_shelves.values())) != len(next_shelves):
            fail("shelf_collision", t, "Two shelves occupy the same cell.")
        if len(set(next_carry.values())) != len(next_carry):
            fail("unique_carrier", t, "Two robots carry the same shelf.")
        for r, s in next_carry.items():
            if any(p == nxt[r] and other != s for other, p in next_shelves.items()):
                fail(
                    "loaded_shelf_collision",
                    t,
                    "A loaded robot intersects another shelf.",
                )
        for key, units in withdrawn.items():
            if units > stock.get(key, 0):
                fail("inventory_available", t, "Delivery exceeds carried-shelf stock.")
        for key, units in fulfilled.items():
            if units > remaining[key]:
                fail("order_remaining", t, "Delivery exceeds remaining order demand.")
        for key, units in withdrawn.items():
            stock[key] -= units
        for key, units in fulfilled.items():
            remaining[key] -= units
        robots, shelves, carrying = nxt, next_shelves, next_carry
        frames.append(frame(t, step_actions))
    complete = all(q == 0 for q in remaining.values())
    if require_complete and not complete:
        fail(
            "all_orders_fulfilled",
            horizon,
            "The plan ends with undelivered order units.",
        )
    counts = Counter(a.kind for a in actions)
    return {
        "valid": True,
        "orders_fulfilled": complete,
        "makespan_steps": horizon,
        "individual_actions": len(actions),
        "action_counts": dict(counts),
        "parallel_steps": sum(len(v) > 1 for v in grouped.values()),
        "frames": frames,
    }
