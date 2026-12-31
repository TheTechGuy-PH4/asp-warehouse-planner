import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET
from warehouse_asp.domain import Instance, Action, InputError
from warehouse_asp.replay import validate, PlanViolation
from warehouse_asp.solver import solve, one_attempt
from warehouse_asp.visualize import viewer, snapshot
from warehouse_asp.cli import main

ROOT = Path(__file__).resolve().parents[1]


def grid(
    width=3,
    height=2,
    robots=None,
    shelves=None,
    stock=None,
    orders=None,
    stations=None,
    highways=(),
):
    lines = []
    positions = {
        "node": {
            f"n{x}_{y}": (x, y)
            for x in range(1, width + 1)
            for y in range(1, height + 1)
        },
        "robot": robots if robots is not None else {"r": (1, 1)},
        "shelf": shelves or {},
        "pickingStation": stations or {},
        "highway": {f"h{i}": p for i, p in enumerate(highways)},
    }
    for kind, items in positions.items():
        for key, (x, y) in items.items():
            lines.append(f"init(object({kind},{key}),value(at,pair({x},{y}))).")
    for (p, s), q in (stock or {}).items():
        lines.append(f"init(object(product,{p}),value(on,pair({s},{q}))).")
    for order, station, product, qty in orders or []:
        station_fact = f"init(object(order,{order}),value(pickingStation,{station}))."
        if station_fact not in lines:
            lines.append(station_fact)
        lines.append(f"init(object(order,{order}),value(line,pair({product},{qty}))).")
    return "\n".join(lines) + "\n"


def a(kind, args=(), step=1, robot="r"):
    return Action(robot, kind, args, step)


class InputTests(unittest.TestCase):
    def test_five_supplied_instances_and_opaque_identifiers(self):
        for path in ROOT.joinpath("instances").glob("*.asp"):
            instance = Instance.load(path)
            self.assertEqual(Instance.parse(instance.canonical), instance)
        demo = Instance.load(ROOT / "instances/tiny-demo.asp")
        self.assertIn("robot_a", demo.robots)

    def test_comments_are_accepted(self):
        self.assertEqual(
            len(Instance.parse("% comment\n" + grid() + "%* block *%").robots), 1
        )

    def test_rules_variables_and_directives_are_rejected(self):
        for suffix in [
            "p :- q.",
            "#const n=4.",
            "#show init/2.",
            "init(object(robot,R),value(at,pair(1,1))).",
            "init(object(robot,x),value(at,pair(1,1))) | init(object(robot,y),value(at,pair(1,1))).",
        ]:
            with self.subTest(suffix=suffix), self.assertRaises(InputError):
                Instance.parse(grid() + suffix)

    def test_duplicate_objects_and_attributes_are_rejected(self):
        with self.assertRaises(InputError):
            Instance.parse(grid() + "init(object(robot,r),value(at,pair(2,1))).")
        with self.assertRaises(InputError):
            Instance.parse(grid() + grid())

    def test_nonrectangular_or_nonpositive_coordinates_are_rejected(self):
        for text in [
            grid().replace("init(object(node,n2_1),value(at,pair(2,1))).", ""),
            grid().replace("pair(1,1)", "pair(0,1)"),
        ]:
            with self.assertRaises(InputError):
                Instance.parse(text)

    def test_invalid_stock_order_station_and_unknown_schema_are_rejected(self):
        cases = [
            grid(stock={("p", "missing"): 1}),
            grid(shelves={"s": (1, 1)}, stock={("p", "s"): 0}),
            grid(
                shelves={"s": (1, 1)},
                stock={("p", "s"): 1},
                orders=[("o", "missing", "p", 1)],
            ),
            grid(
                shelves={"s": (1, 1)},
                stock={("p", "s"): 1},
                stations={"p1": (2, 1)},
                orders=[("o", "p1", "p", 2)],
            ),
            grid() + "init(object(thing,x),value(at,pair(1,1))).",
        ]
        for text in cases:
            with self.subTest(text=text), self.assertRaises(InputError):
                Instance.parse(text)

    def test_initial_collisions_highway_shelf_and_offgrid_are_rejected(self):
        for text in [
            grid(robots={"r": (1, 1), "s": (1, 1)}),
            grid(shelves={"s": (1, 1)}, highways=[(1, 1)]),
            grid(robots={"r": (9, 1)}),
        ]:
            with self.assertRaises(InputError):
                Instance.parse(text)

    def test_instances_are_immutable(self):
        instance = Instance.parse(grid())
        with self.assertRaises(TypeError):
            instance.robots["r"] = (2, 1)
        with self.assertRaises(AttributeError):
            instance.highways.add((1, 1))

    def test_action_roundtrip_and_invalid_shapes(self):
        original = (
            a("move", (1, 0)),
            a("pickup", step=2),
            a("deliver", ("o", "p", 1), step=3),
        )
        self.assertEqual(Action.parse("\n".join(x.asp() for x in original)), original)
        for text in [
            "occurs(object(robot,r),deliver(o,p,0),1).",
            "occurs(object(robot,r),pickup(1),1).",
            "occurs(object(robot,r),jump,1).",
            "occurs(object(robot,r),pickup,0).",
        ]:
            with self.assertRaises(InputError):
                Action.parse(text)


class ReplayTests(unittest.TestCase):
    def violation(self, instance, actions, rule):
        with self.assertRaises(PlanViolation) as caught:
            validate(Instance.parse(instance), actions, False)
        self.assertEqual(caught.exception.rule, rule)

    def test_hand_computed_delivery_with_order_and_station_ids_different(self):
        instance = Instance.load(ROOT / "instances/tiny-demo.asp")
        plan = [
            a("pickup", robot="robot_a"),
            a("move", (1, 0), 2, "robot_a"),
            a("deliver", ("order_z", "part", 2), 3, "robot_a"),
        ]
        r = validate(instance, plan)
        self.assertTrue(r["orders_fulfilled"])
        self.assertEqual(r["makespan_steps"], 3)
        self.assertEqual(r["frames"][-1]["stock"][0]["units"], 0)
        self.assertEqual(r["frames"][-1]["robots"][0]["shelf"], "shelf_a")

    def test_partial_deliveries_reduce_stock_and_demand(self):
        instance = Instance.parse(
            grid(
                shelves={"s": (1, 1)},
                stock={("p", "s"): 3},
                stations={"b": (1, 1)},
                orders=[("z", "b", "p", 3)],
            )
        )
        r = validate(
            instance,
            [
                a("pickup"),
                a("deliver", ("z", "p", 1), 2),
                a("deliver", ("z", "p", 2), 3),
            ],
        )
        self.assertEqual(r["frames"][2]["remaining"][0]["units"], 2)
        self.assertEqual(r["frames"][-1]["remaining"][0]["units"], 0)

    def test_original_worked_example_has_24_actions_in_13_steps(self):
        r = validate(
            Instance.load(ROOT / "instances/inst1.asp"),
            Action.parse(
                (ROOT / "artifacts/original/fixed-example-plan.asp").read_text()
            ),
        )
        self.assertEqual(
            (r["makespan_steps"], r["individual_actions"], r["parallel_steps"]),
            (13, 24, 11),
        )
        self.assertEqual(
            r["action_counts"], {"move": 14, "pickup": 4, "deliver": 4, "putdown": 2}
        )

    def test_duplicate_actions_known_robot_and_cardinal_move(self):
        self.violation(grid(), [a("pickup"), a("move", (1, 0))], "one_action_per_robot")
        self.violation(grid(), [a("move", (1, 0), robot="unknown")], "known_robot")
        self.violation(grid(), [a("move", (1, 1))], "cardinal_move")
        self.violation(grid(), [a("move", (-1, 0))], "grid_bounds")

    def test_robot_destination_collision_and_headon_swap(self):
        text = grid(robots={"r": (1, 1), "b": (2, 1)})
        self.violation(text, [a("move", (1, 0))], "robot_collision")
        self.violation(
            text, [a("move", (1, 0)), a("move", (-1, 0), robot="b")], "head_on_swap"
        )

    def test_following_into_vacated_cell_is_allowed(self):
        r = validate(
            Instance.parse(grid(robots={"r": (1, 1), "b": (2, 1)})),
            [a("move", (1, 0)), a("move", (1, 0), robot="b")],
        )
        self.assertEqual(r["parallel_steps"], 1)

    def test_unloaded_robot_can_move_under_shelf(self):
        r = validate(Instance.parse(grid(shelves={"s": (2, 1)})), [a("move", (1, 0))])
        self.assertEqual(r["frames"][-1]["robots"][0]["x"], 2)

    def test_loaded_robot_cannot_move_through_stationary_shelf(self):
        self.violation(
            grid(shelves={"s": (1, 1), "s2": (2, 1)}),
            [a("pickup"), a("move", (1, 0), 2)],
            "shelf_collision",
        )

    def test_pickup_requires_stationary_shelf_and_unloaded_robot(self):
        self.violation(grid(), [a("pickup")], "pickup_colocation")
        self.violation(
            grid(shelves={"s": (1, 1)}),
            [a("pickup"), a("pickup", step=2)],
            "pickup_empty_robot",
        )

    def test_putdown_requires_load_and_nonhighway(self):
        self.violation(grid(), [a("putdown")], "putdown_loaded_robot")
        self.violation(
            grid(shelves={"s": (1, 1)}, highways=[(2, 1)]),
            [a("pickup"), a("move", (1, 0), 2), a("putdown", step=3)],
            "highway_putdown",
        )
        r = validate(
            Instance.parse(grid(shelves={"s": (1, 1)})),
            [a("pickup"), a("putdown", step=2)],
        )
        self.assertIsNone(r["frames"][-1]["robots"][0]["shelf"])

    def test_delivery_needs_order_station_and_carried_stock(self):
        text = grid(
            shelves={"s": (1, 1)},
            stock={("p", "s"): 2},
            stations={"b": (2, 1)},
            orders=[("z", "b", "p", 1)],
        )
        self.violation(text, [a("deliver", ("unknown", "p", 1))], "ordered_product")
        self.violation(
            text, [a("pickup"), a("deliver", ("z", "p", 1), 2)], "delivery_station"
        )
        self.violation(
            text,
            [a("move", (1, 0)), a("deliver", ("z", "p", 1), 2)],
            "delivery_loaded_robot",
        )
        self.violation(
            text,
            [a("pickup"), a("move", (1, 0), 2), a("deliver", ("z", "p", 2), 3)],
            "order_remaining",
        )
        text = grid(
            shelves={"s": (1, 1), "s2": (3, 1)},
            stock={("p", "s"): 1, ("p", "s2"): 1},
            stations={"b": (1, 1)},
            orders=[("z", "b", "p", 2)],
        )
        self.violation(
            text, [a("pickup"), a("deliver", ("z", "p", 2), 2)], "inventory_available"
        )

    def test_incomplete_plan_and_prefix_replay_are_distinct(self):
        instance = Instance.load(ROOT / "instances/tiny-demo.asp")
        with self.assertRaises(PlanViolation):
            validate(instance, [])
        self.assertFalse(validate(instance, [], False)["orders_fulfilled"])

    def test_idle_steps_and_frame_snapshots_do_not_alias(self):
        r = validate(Instance.parse(grid()), [a("move", (1, 0), 3)])
        self.assertEqual(len(r["frames"]), 4)
        self.assertEqual(r["frames"][0]["robots"][0]["x"], 1)
        self.assertEqual(r["frames"][3]["robots"][0]["x"], 2)

    def test_replay_limit_and_invalid_action_objects(self):
        with self.assertRaises(InputError):
            validate(Instance.parse(grid()), [a("move", (1, 0), 10001)])
        with self.assertRaises(InputError):
            validate(Instance.parse(grid()), ["move"])


class SolverTests(unittest.TestCase):
    def test_tiny_minimum_proven_by_exhausting_lower_horizons(self):
        text = (ROOT / "instances/tiny-demo.asp").read_text()
        result = solve(text, max_horizon=4, timeout=8)
        self.assertEqual(result["status"], "SAT")
        self.assertTrue(result["minimum_makespan_proven"])
        self.assertEqual(
            [r["status"] for r in result["attempts"]],
            ["UNSAT", "UNSAT", "UNSAT", "SAT"],
        )
        self.assertEqual(result["replay"]["makespan_steps"], 3)

    def test_no_orders_zero_step_solution(self):
        result = solve(grid(), max_horizon=0, timeout=8)
        self.assertEqual(result["status"], "SAT")
        self.assertTrue(result["minimum_makespan_proven"])
        self.assertEqual(result["actions"], [])

    def test_unsat_within_bound_does_not_mean_global_infeasibility(self):
        result = solve(
            (ROOT / "instances/tiny-demo.asp").read_text(), max_horizon=2, timeout=8
        )
        self.assertEqual(result["status"], "NO_PLAN_WITHIN_BOUND")
        self.assertFalse(result["minimum_makespan_proven"])

    def test_fixed_horizon_is_not_an_optimality_proof(self):
        result = solve(
            (ROOT / "instances/tiny-demo.asp").read_text(), fixed_horizon=4, timeout=8
        )
        self.assertEqual(result["status"], "SAT")
        self.assertFalse(result["minimum_makespan_proven"])

    def test_timeout_stops_search_without_claiming_a_minimum(self):
        with patch(
            "warehouse_asp.solver.one_attempt",
            return_value={"status": "TIMEOUT", "horizon": 0},
        ):
            result = solve(grid(), 4, 1)
        self.assertEqual(result["status"], "TIMEOUT")
        self.assertFalse(result["minimum_makespan_proven"])
        self.assertEqual(len(result["attempts"]), 1)

    def test_subprocess_timeout_is_caught(self):
        import subprocess

        with patch(
            "warehouse_asp.solver.subprocess.run",
            side_effect=subprocess.TimeoutExpired("worker", 0.1),
        ):
            self.assertEqual(one_attempt(grid(), 1, 0.1)["status"], "TIMEOUT")

    def test_invalid_limits_fail_before_solver(self):
        for horizon, timeout in [
            (-1, 1),
            (101, 1),
            (True, 1),
            (1, 0),
            (1, float("nan")),
        ]:
            with self.assertRaises(InputError):
                one_attempt(grid(), horizon, timeout)

    def test_fixed_plan_checks_delivery_quantities_and_station_mapping(self):
        text = (ROOT / "instances/tiny-demo.asp").read_text()
        good = [
            a("pickup", robot="robot_a"),
            a("move", (1, 0), 2, "robot_a"),
            a("deliver", ("order_z", "part", 2), 3, "robot_a"),
        ]
        self.assertEqual(
            one_attempt(text, 3, 8, "\n".join(x.asp() for x in good))["status"], "SAT"
        )
        bad = good[:-1] + [a("deliver", ("order_z", "part", 3), 3, "robot_a")]
        self.assertEqual(
            one_attempt(text, 3, 8, "\n".join(x.asp() for x in bad))["status"], "UNSAT"
        )

    def test_asp_and_replay_agree_on_collision_mutations(self):
        cases = [
            (grid(robots={"r": (1, 1), "b": (2, 1)}), [a("move", (1, 0))]),
            (
                grid(robots={"r": (1, 1), "b": (2, 1)}),
                [a("move", (1, 0)), a("move", (-1, 0), robot="b")],
            ),
            (
                grid(shelves={"s": (1, 1), "s2": (2, 1)}),
                [a("pickup"), a("move", (1, 0), 2)],
            ),
            (
                grid(shelves={"s": (1, 1)}, highways=[(2, 1)]),
                [a("pickup"), a("move", (1, 0), 2), a("putdown", step=3)],
            ),
        ]
        for text, actions in cases:
            with self.subTest(actions=actions):
                with self.assertRaises(PlanViolation):
                    validate(Instance.parse(text), actions)
                result = one_attempt(
                    text,
                    max(x.step for x in actions),
                    8,
                    "\n".join(x.asp() for x in actions),
                )
                self.assertEqual(result["status"], "UNSAT")

    def test_asp_allows_following_and_under_shelf_movement(self):
        for text, actions in [
            (
                grid(robots={"r": (1, 1), "b": (2, 1)}),
                [a("move", (1, 0)), a("move", (1, 0), robot="b")],
            ),
            (grid(shelves={"s": (2, 1)}), [a("move", (1, 0))]),
        ]:
            self.assertEqual(
                one_attempt(text, 1, 8, "\n".join(x.asp() for x in actions))["status"],
                "SAT",
            )


class ArtifactTests(unittest.TestCase):
    def test_cli_saves_checked_plan_and_refuses_overwrite(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "run"
            self.assertEqual(
                main(
                    [
                        "solve",
                        str(ROOT / "instances/tiny-demo.asp"),
                        "--max-horizon",
                        "3",
                        "--out",
                        str(output),
                    ]
                ),
                0,
            )
            result = json.loads((output / "run.json").read_text())
            self.assertEqual(result["status"], "SAT")
            self.assertTrue((output / "replay.html").is_file())
            with self.assertRaises(SystemExit):
                main(
                    [
                        "solve",
                        str(ROOT / "instances/tiny-demo.asp"),
                        "--out",
                        str(output),
                    ]
                )

    def test_svg_is_well_formed_and_html_embeds_data_safely(self):
        instance = Instance.parse(grid(robots={'"</script>"': (1, 1)}))
        r = validate(instance, [])
        ET.fromstring(snapshot(instance, r["frames"][0]))
        page = viewer(instance, r)
        self.assertIn("\\u003c/script>", page)
        self.assertNotIn('"id": "</script>"', page)


if __name__ == "__main__":
    unittest.main()
