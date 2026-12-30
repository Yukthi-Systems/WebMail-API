# Copyright (C) 2026 Yukthi Systems Private Limited
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License version 3
# as published by the Free Software Foundation.
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
# You should have received a copy of the GNU General Public License
# version 3 along with this program. If not, see
# <https://www.gnu.org/licenses/>.


import re

from src.utils.base.libraries import SieveFiltersSet, SieveCommands


class DuplicateCommand(SieveCommands.TestCommand):
    """The "duplicate" test (RFC 7352), which sievelib doesn't have"""
    args_definition = []
    extension = "duplicate"


SieveCommands.add_commands([DuplicateCommand])


def _escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace('"', '\\"')


def _quote(text: str) -> str:
    return f'"{_escape(text)}"'


def _read_strings(source: str) -> list[str]:
    """The strings of a Sieve string ("a") or string list (["a", "b"])"""
    return [re.sub(r"\\(.)", r"\1", text, flags=re.DOTALL) for text in re.findall(r'"((?:[^"\\]|\\.)*)"', source, flags=re.DOTALL)]


def _prepare_condition(condition: tuple) -> tuple:
    """Escape the values of a condition, sievelib writes them as they are"""
    name = condition[0]
    if name in ("true", "false", "size", "envelope") or condition in (("message", ":is", "duplicate"), ("message", ":notis", "duplicate")):
        return condition
    if name in ("exists", "notexists"):
        return (name, *map(_escape, condition[1:]))
    if name == "body":
        return (*condition[:3], *map(_escape, condition[3:]))
    if name == "currentdate" and len(condition) == 6:
        return (*condition[:5], _escape(condition[5]))
    if name == "date" and len(condition) == 6:
        # The operator goes second, where sievelib looks for ":not"
        _, zone_tag, zone, operator, date_part, value = condition
        return (name, operator, zone_tag, zone, date_part, value)
    # Quoted, so a header like "notes" is not taken for a "not" test
    return (_quote(name), condition[1], *map(_quote, condition[2:]))


def _prepare_action(action: tuple) -> tuple:
    """Escape the values of an action, and write the flags as one list"""
    name, *args = action
    if name in ("setflag", "addflag", "removeflag"):
        flags = [flag for arg in args for flag in (arg if isinstance(arg, list) else [arg])]
        return (name, [_escape(flag) for flag in flags])
    return (name, *(
        _quote(arg) if isinstance(arg, str) and not (index < len(args) - 1 and re.fullmatch(r":[a-z]+", arg)) else arg
        for index, arg in enumerate(args)
    ))


class FiltersSet(SieveFiltersSet):
    """
    The sievelib filters set, which also:
    - has the "duplicate" and "date" tests:
      ("message", ":is" / ":notis", "duplicate")
      ("date", ":zone", "+0530", ":is", "year", "2026"), or ("date", ":originalzone", "", ...)
    - gives back the values exactly as they were saved (commas, quotes, backslashes, several flags)
    """
    def from_parser_result(self, parser) -> None:
        super().from_parser_result(parser)
        for filter_ in self.filters:
            for node in filter_["content"].walk():
                for arguments in (node.arguments, node.extra_arguments):
                    for name, value in arguments.items():
                        # sievelib removes the quotes at the end of the values when it writes a list
                        if isinstance(value, list) and all(isinstance(item, str) for item in value):
                            arguments[name] = f"[{', '.join(value)}]"

    def addfilter(self, name, conditions, actions, matchtype="anyof") -> None:
        super().addfilter(name, [_prepare_condition(c) for c in conditions], [_prepare_action(a) for a in actions], matchtype)

    def updatefilter(self, oldname, newname, conditions, actions, matchtype="anyof") -> bool:
        return super().updatefilter(oldname, newname, [_prepare_condition(c) for c in conditions], [_prepare_action(a) for a in actions], matchtype)

    def check_if_arg_is_extension(self, arg) -> None:
        if isinstance(arg, str):    # sievelib fails on a list (the flags)
            super().check_if_arg_is_extension(arg)

    def _FiltersSet__build_condition(self, condition, parent, tag=None):
        """sievelib calls this for the conditions it has no test for, and adds the "not" itself"""
        if condition[0] == "message":
            self.require("duplicate")
            return DuplicateCommand(parent)

        if condition[0] == "date":
            _, operator, zone_tag, zone, date_part, value = condition
            self.require("date")
            command = SieveCommands.DateCommand(parent)
            command.check_next_arg("tag", zone_tag)
            if zone_tag == ":zone":
                command.check_next_arg("string", _quote(zone))
            command.check_next_arg("tag", tag or operator)
            for argument in ("date", date_part, value):
                command.check_next_arg("string", _quote(argument))
            return command

        return super()._FiltersSet__build_condition(condition, parent, tag)

    def get_filter_conditions(self, name: str) -> list[tuple] | None:
        filter_ = self.getfilter(name)
        if not filter_:
            return None

        conditions = []
        negated = False
        for node in filter_.walk():
            if isinstance(node, SieveCommands.NotCommand):
                negated = True
                continue
            condition = self._read_condition(node, "not" if negated else "")
            if condition:
                conditions.append(condition)
                negated = False
        return conditions

    @staticmethod
    def _read_condition(node, negation: str) -> tuple | None:
        arguments, extra = node.arguments, node.extra_arguments
        operator = f":{negation}{arguments.get('match-type', ':is')[1:]}"

        if node.name == "duplicate":
            return ("message", operator, "duplicate")
        if node.name == "header":
            return (*_read_strings(arguments["header-names"]), operator, *_read_strings(arguments["key-list"]))
        if node.name == "exists":
            return (f"{negation}exists", *_read_strings(arguments["header-names"]))
        if node.name == "body":
            return ("body", arguments.get("body-transform", ":text"), operator, *_read_strings(arguments["key-list"]))
        if node.name in ("date", "currentdate"):
            zone = "".join(_read_strings(extra.get("zone", "")))
            comparison = _read_strings(extra.get("match-type", ""))    # For :value and :count
            return (node.name, arguments.get("zone", ":zone"), zone, operator, *comparison, *_read_strings(arguments["date-part"]), *_read_strings(arguments["key-list"]))
        if node.name == "envelope":
            return ("envelope", operator, *node.args_as_tuple()[2:])
        if node.name == "size":
            return node.args_as_tuple()
        return None

    def get_filter_actions(self, name: str) -> list[tuple] | None:
        filter_ = self.getfilter(name)
        if not filter_:
            return None

        return [
            (node.name, *(
                text
                for value in node.arguments.values()
                for text in (_read_strings(value) if value.startswith(('"', "[")) else [value])
            ))
            for node in filter_.walk() if isinstance(node, SieveCommands.ActionCommand)
        ]
