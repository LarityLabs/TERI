from __future__ import annotations

from pathlib import Path
import unittest

from tools.doldoc import Argument, ColorName, Command, DolDocParseError, Flag, Text, parse, serialize


FIXTURE = Path(__file__).parent / "fixtures" / "doldoc" / "minimal.dd"


class DolDocSubsetTests(unittest.TestCase):
    def test_synthetic_fixture_parses_and_round_trips_exactly(self) -> None:
        source = FIXTURE.read_text(encoding="utf-8")
        nodes = parse(source)
        self.assertEqual(serialize(nodes), source)

        commands = [node for node in nodes if isinstance(node, Command)]
        self.assertEqual([node.code for node in commands], ["FG", "TX", "UL", "UL", "ID", "LK", "SP"])
        self.assertEqual(commands[0].arguments[0].value, "7")
        self.assertEqual(commands[1].flags, (Flag(enabled=True, code="CX"),))
        self.assertEqual(commands[-2].arguments[0].value, '"FI::/TERI/Guide.DD"')
        self.assertEqual(commands[-2].arguments[1], Argument(value='"Open guide"', key="A", raw='A="Open guide"'))

        sprite = commands[-1]
        self.assertEqual(sprite.code, "SP")
        self.assertEqual(sprite.arguments[0].value, '"TERI sample graphic"')
        self.assertEqual(sprite.arguments[1], Argument(value="17", key="BI", raw="BI=17"))

    def test_sprite_reference_is_preserved_as_inert_arguments(self) -> None:
        source = '$SP,"sprite resource",BI=23$'
        command = parse(source)[0]
        self.assertIsInstance(command, Command)
        self.assertEqual(command.code, "SP")
        self.assertEqual(
            command.arguments,
            (
                Argument(value='"sprite resource"', raw='"sprite resource"'),
                Argument(value="23", key="BI", raw="BI=23"),
            ),
        )
        self.assertEqual(serialize((command,)), source)

    def test_color_name_and_plain_text_are_distinct_nodes(self) -> None:
        nodes = parse("$BLUE$plain text\n")
        self.assertIsInstance(nodes[0], ColorName)
        self.assertEqual(nodes[0].name, "BLUE")
        self.assertEqual(nodes[1], Text("plain text\n"))
        self.assertEqual(serialize(nodes), "$BLUE$plain text\n")

    def test_commas_inside_quoted_values_do_not_split_arguments(self) -> None:
        source = '$LK,"FI::/TERI/Guide,Part2.DD",A="Guide, part 2"$'
        command = parse(source)[0]
        self.assertIsInstance(command, Command)
        self.assertEqual(len(command.arguments), 2)
        self.assertEqual(command.arguments[0].value, '"FI::/TERI/Guide,Part2.DD"')
        self.assertEqual(command.arguments[1].value, '"Guide, part 2"')
        self.assertEqual(serialize((command,)), source)

    def test_unterminated_tag_is_rejected(self) -> None:
        with self.assertRaisesRegex(DolDocParseError, "unterminated DolDoc tag"):
            parse("text $FG,7")

    def test_unterminated_quote_is_rejected(self) -> None:
        with self.assertRaisesRegex(DolDocParseError, "unterminated quoted argument"):
            parse('$LK,"FI::/TERI/Guide.DD,A="label"$')

    def test_unknown_commands_are_not_silently_accepted(self) -> None:
        with self.assertRaisesRegex(DolDocParseError, "outside the supported subset"):
            parse("$QZ,\"unsupported\"$")

    def test_serializer_builds_a_command_from_structured_nodes(self) -> None:
        command = Command(
            code="FG",
            arguments=(Argument(value="7"),),
        )
        self.assertEqual(serialize((command,)), "$FG,7$")


if __name__ == "__main__":
    unittest.main()
