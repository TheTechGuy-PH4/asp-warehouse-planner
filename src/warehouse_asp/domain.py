"""Strict ground-fact input and immutable warehouse data."""

from dataclasses import dataclass
from types import MappingProxyType
from pathlib import Path
import clingo
import clingo.ast


class InputError(ValueError):
    pass


def call(term, name, arity):
    if (
        term.type != clingo.SymbolType.Function
        or term.name != name
        or len(term.arguments) != arity
        or not term.positive
    ):
        raise InputError(f"Expected {name}/{arity}: {term}")
    return term.arguments


def integer(term, positive=False):
    if term.type != clingo.SymbolType.Number or (positive and term.number < 1):
        raise InputError(f"Expected {'positive ' if positive else ''}integer: {term}")
    return term.number


def identifier(term):
    if term.type in (clingo.SymbolType.Infimum, clingo.SymbolType.Supremum):
        raise InputError("Unbounded identifiers are not supported.")
    return str(term)


def facts(text, signature):
    output = []

    def accept(node):
        if node.ast_type == clingo.ast.ASTType.Comment:
            return
        if node.ast_type == clingo.ast.ASTType.Program:
            if node.name != "base" or node.parameters:
                raise InputError("Only ground facts are accepted.")
            return
        if node.ast_type != clingo.ast.ASTType.Rule or node.body:
            raise InputError(
                "Only ground facts are accepted; rules and directives are rejected."
            )
        h = node.head
        if (
            h.ast_type != clingo.ast.ASTType.Literal
            or h.sign != clingo.ast.Sign.NoSign
            or h.atom.ast_type != clingo.ast.ASTType.SymbolicAtom
        ):
            raise InputError("Expected a positive ground fact.")
        try:
            term = clingo.parse_term(str(h.atom.symbol))
        except RuntimeError as exc:
            raise InputError("Facts must be ground.") from exc
        call(term, *signature)
        output.append(term)

    try:
        clingo.ast.parse_string(text, accept, logger=lambda *_: None)
    except RuntimeError as exc:
        raise InputError("Invalid ASP fact syntax.") from exc
    return output


def unique(mapping, key, value):
    if key in mapping:
        raise InputError(f"Duplicate object/attribute: {key}")
    mapping[key] = value


@dataclass(frozen=True)
class Instance:
    nodes: dict
    highways: frozenset
    stations: dict
    robots: dict
    shelves: dict
    stock: dict
    demand: dict
    order_station: dict
    canonical: str

    def __post_init__(self):
        for name in (
            "nodes",
            "stations",
            "robots",
            "shelves",
            "stock",
            "demand",
            "order_station",
        ):
            object.__setattr__(self, name, MappingProxyType(dict(getattr(self, name))))
        object.__setattr__(self, "highways", frozenset(self.highways))
        cells = set(self.nodes.values())
        if not cells or len(cells) != len(self.nodes):
            raise InputError("Grid cells must be nonempty and unique.")
        if any(type(v) is not int or v < 1 for xy in cells for v in xy):
            raise InputError("Coordinates must be positive integers.")
        if max(x for x, y in cells) * max(y for x, y in cells) != len(cells):
            raise InputError(
                "The grid must be rectangular, start at (1,1), and have no holes."
            )
        if not self.robots:
            raise InputError("At least one robot is required.")
        for name in ("stations", "robots", "shelves"):
            if any(p not in cells for p in getattr(self, name).values()):
                raise InputError(f"{name} must be on the grid.")
        if not self.highways <= cells:
            raise InputError("Highways must be on the grid.")
        for name in ("robots", "shelves"):
            positions = list(getattr(self, name).values())
            if len(set(positions)) != len(positions):
                raise InputError(f"Initial {name} positions must be distinct.")
        if self.highways & set(self.shelves.values()):
            raise InputError("Shelves cannot start on highways.")
        for (product, shelf), qty in self.stock.items():
            if shelf not in self.shelves or type(qty) is not int or qty <= 0:
                raise InputError("Stock needs an existing shelf and positive units.")
        orders = {o for o, p in self.demand}
        if orders != set(self.order_station) or any(
            p not in self.stations for p in self.order_station.values()
        ):
            raise InputError(
                "Each order must have lines and exactly one existing picking station."
            )
        supply = {}
        requested = {}
        for (p, s), q in self.stock.items():
            supply[p] = supply.get(p, 0) + q
        for (o, p), q in self.demand.items():
            if type(q) is not int or q <= 0:
                raise InputError("Order units must be positive integers.")
            requested[p] = requested.get(p, 0) + q
        if any(q > supply.get(p, 0) for p, q in requested.items()):
            raise InputError("Demand exceeds available initial stock.")

    @property
    def cells(self):
        return frozenset(self.nodes.values())

    @classmethod
    def parse(cls, text):
        terms = facts(text, ("init", 2))
        positions = {
            k: {} for k in ("node", "highway", "pickingStation", "robot", "shelf")
        }
        stock, demand, orders = {}, {}, {}
        for term in terms:
            obj, val = call(term, "init", 2)
            kind, label = call(obj, "object", 2)
            if (
                kind.type != clingo.SymbolType.Function
                or kind.arguments
                or not kind.positive
            ):
                raise InputError("Invalid object type.")
            name = kind.name
            key = identifier(label)
            field, value = call(val, "value", 2)
            if (
                field.type != clingo.SymbolType.Function
                or field.arguments
                or not field.positive
            ):
                raise InputError("Invalid attribute.")
            attr = field.name
            if name in positions and attr == "at":
                x, y = call(value, "pair", 2)
                unique(positions[name], key, (integer(x, True), integer(y, True)))
            elif name == "product" and attr == "on":
                shelf, qty = call(value, "pair", 2)
                unique(stock, (key, identifier(shelf)), integer(qty, True))
            elif name == "order" and attr == "line":
                product, qty = call(value, "pair", 2)
                unique(demand, (key, identifier(product)), integer(qty, True))
            elif name == "order" and attr == "pickingStation":
                unique(orders, key, identifier(value))
            else:
                raise InputError(f"Unsupported warehouse fact: {term}")
        return cls(
            positions["node"],
            frozenset(positions["highway"].values()),
            positions["pickingStation"],
            positions["robot"],
            positions["shelf"],
            stock,
            demand,
            orders,
            "\n".join(sorted(str(t) + "." for t in terms)) + "\n",
        )

    @classmethod
    def load(cls, path):
        return cls.parse(Path(path).read_text(encoding="utf-8-sig"))


@dataclass(frozen=True)
class Action:
    robot: str
    kind: str
    args: tuple
    step: int

    def __post_init__(self):
        if type(self.step) is not int or self.step < 1:
            raise InputError("Action steps must be positive integers.")
        if not isinstance(self.robot, str) or not self.robot:
            raise InputError("Robot identifiers must be canonical ground-term strings.")
        try:
            clingo.parse_term(self.robot)
        except RuntimeError as exc:
            raise InputError("Invalid robot identifier.") from exc
        object.__setattr__(self, "args", tuple(self.args))
        if self.kind == "move":
            if len(self.args) != 2 or any(type(v) is not int for v in self.args):
                raise InputError("A move needs two integer offsets.")
        elif self.kind in ("pickup", "putdown"):
            if self.args:
                raise InputError("Pickup/putdown take no arguments.")
        elif self.kind == "deliver":
            if (
                len(self.args) != 3
                or type(self.args[2]) is not int
                or self.args[2] <= 0
            ):
                raise InputError("A delivery needs order, product, and positive units.")
            for v in self.args[:2]:
                if not isinstance(v, str):
                    raise InputError("Identifiers must be strings.")
                try:
                    clingo.parse_term(v)
                except RuntimeError as exc:
                    raise InputError("Invalid delivery identifier.") from exc
        else:
            raise InputError(f"Unknown action: {self.kind}")

    def asp(self):
        a = self.kind
        if self.args:
            a += "(" + ",".join(str(v) for v in self.args) + ")"
        return f"occurs(object(robot,{self.robot}),{a},{self.step})."

    @classmethod
    def parse(cls, text):
        output = []
        for term in facts(text, ("occurs", 3)):
            obj, action, step = call(term, "occurs", 3)
            kind, robot = call(obj, "object", 2)
            if str(kind) != "robot":
                raise InputError("Only robot actions are accepted.")
            if action.type != clingo.SymbolType.Function or not action.positive:
                raise InputError("Invalid action term.")
            if action.name == "move":
                args = tuple(integer(v) for v in call(action, "move", 2))
            elif action.name == "deliver":
                o, p, u = call(action, "deliver", 3)
                args = (identifier(o), identifier(p), integer(u, True))
            elif action.name in ("pickup", "putdown"):
                call(action, action.name, 0)
                args = ()
            else:
                raise InputError(f"Unknown action: {action}")
            output.append(
                cls(identifier(robot), action.name, args, integer(step, True))
            )
        return tuple(
            sorted(output, key=lambda a: (a.step, a.robot, a.kind, str(a.args)))
        )
