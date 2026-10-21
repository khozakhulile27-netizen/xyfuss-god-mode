import ast
from pathlib import Path


def _online_work_menu():
    source_path = Path(__file__).resolve().parents[1] / "xyfuss.py"
    source = source_path.read_text(encoding="utf-8")
    tree = ast.parse(source, filename=str(source_path))

    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == "online_work_menu":
            return node

    raise AssertionError("online_work_menu function was not found")


def test_option_9_routes_to_authenticated_execution_command():
    menu = _online_work_menu()

    for node in ast.walk(menu):
        if not isinstance(node, ast.If):
            continue

        condition = node.test
        if not (
            isinstance(condition, ast.Compare)
            and isinstance(condition.left, ast.Name)
            and condition.left.id == "option"
            and len(condition.ops) == 1
            and isinstance(condition.ops[0], ast.Eq)
            and len(condition.comparators) == 1
            and isinstance(condition.comparators[0], ast.Constant)
            and condition.comparators[0].value == "9"
        ):
            continue

        expected = ast.parse(
            'kernel.command_center.execute("work mission execute")'
        ).body[0]

        assert any(
            ast.dump(statement) == ast.dump(expected)
            for statement in node.body
        ), "Option 9 must route to work mission execute"
        return

    raise AssertionError("Option 9 branch was not found")


def test_option_9_is_not_in_disconnected_fallback():
    menu = _online_work_menu()

    for node in ast.walk(menu):
        if not isinstance(node, ast.If):
            continue

        condition = node.test
        if not (
            isinstance(condition, ast.Compare)
            and isinstance(condition.left, ast.Name)
            and condition.left.id == "option"
            and len(condition.ops) == 1
            and isinstance(condition.ops[0], ast.In)
        ):
            continue

        container = condition.comparators[0]
        if isinstance(container, (ast.Set, ast.Tuple, ast.List)):
            values = {
                item.value
                for item in container.elts
                if isinstance(item, ast.Constant)
            }
            assert "9" not in values
            return

    raise AssertionError("Disconnected-option fallback was not found")


def test_option_10_routes_to_read_only_work_results_command():
    menu = _online_work_menu()

    for node in ast.walk(menu):
        if not isinstance(node, ast.If):
            continue

        condition = node.test
        if not (
            isinstance(condition, ast.Compare)
            and isinstance(condition.left, ast.Name)
            and condition.left.id == "option"
            and len(condition.ops) == 1
            and isinstance(condition.ops[0], ast.Eq)
            and len(condition.comparators) == 1
            and isinstance(condition.comparators[0], ast.Constant)
            and condition.comparators[0].value == "10"
        ):
            continue

        expected = ast.parse(
            'kernel.command_center.execute("work results")'
        ).body[0]
        assert any(
            ast.dump(statement) == ast.dump(expected)
            for statement in node.body
        ), "Option 10 must route to work results"
        return

    raise AssertionError("Option 10 branch was not found")


def test_option_10_is_not_in_disconnected_fallback():
    menu = _online_work_menu()

    for node in ast.walk(menu):
        if not isinstance(node, ast.If):
            continue

        condition = node.test
        if not (
            isinstance(condition, ast.Compare)
            and isinstance(condition.left, ast.Name)
            and condition.left.id == "option"
            and len(condition.ops) == 1
            and isinstance(condition.ops[0], ast.In)
        ):
            continue

        container = condition.comparators[0]
        if isinstance(container, (ast.Set, ast.Tuple, ast.List)):
            values = {
                item.value
                for item in container.elts
                if isinstance(item, ast.Constant)
            }
            assert "10" not in values
            return

    raise AssertionError("Disconnected-option fallback was not found")


def test_option_11_routes_to_read_only_delivery_status_command():
    menu = _online_work_menu()

    for node in ast.walk(menu):
        if not isinstance(node, ast.If):
            continue

        condition = node.test
        if not (
            isinstance(condition, ast.Compare)
            and isinstance(condition.left, ast.Name)
            and condition.left.id == "option"
            and len(condition.ops) == 1
            and isinstance(condition.ops[0], ast.Eq)
            and len(condition.comparators) == 1
            and isinstance(condition.comparators[0], ast.Constant)
            and condition.comparators[0].value == "11"
        ):
            continue

        expected = ast.parse(
            'kernel.command_center.execute("work delivery status")'
        ).body[0]

        assert any(
            ast.dump(statement) == ast.dump(expected)
            for statement in node.body
        ), "Option 11 must route to work delivery status"
        return

    raise AssertionError("Option 11 branch was not found")


def test_option_11_is_not_in_disconnected_fallback():
    menu = _online_work_menu()

    for node in ast.walk(menu):
        if not isinstance(node, ast.If):
            continue

        condition = node.test
        if not (
            isinstance(condition, ast.Compare)
            and isinstance(condition.left, ast.Name)
            and condition.left.id == "option"
            and len(condition.ops) == 1
            and isinstance(condition.ops[0], ast.In)
            and len(condition.comparators) == 1
        ):
            continue

        container = condition.comparators[0]
        if isinstance(container, (ast.Set, ast.Tuple, ast.List)):
            values = {
                item.value
                for item in container.elts
                if isinstance(item, ast.Constant)
            }
            assert "11" not in values
            return

    raise AssertionError("Disconnected-option fallback was not found")


def test_option_12_routes_to_revenue_transactions_command():
    menu = _online_work_menu()

    for node in ast.walk(menu):
        if not isinstance(node, ast.If):
            continue

        condition = node.test
        if not (
            isinstance(condition, ast.Compare)
            and isinstance(condition.left, ast.Name)
            and condition.left.id == "option"
            and len(condition.ops) == 1
            and isinstance(condition.ops[0], ast.Eq)
            and len(condition.comparators) == 1
            and isinstance(condition.comparators[0], ast.Constant)
            and condition.comparators[0].value == "12"
        ):
            continue

        expected = ast.parse(
            'kernel.command_center.execute("revenue transactions")'
        ).body[0]
        assert any(
            ast.dump(statement) == ast.dump(expected)
            for statement in node.body
        ), "Option 12 must route to revenue transactions"
        return

    raise AssertionError("Option 12 branch was not found")


def test_option_12_is_not_in_disconnected_fallback():
    menu = _online_work_menu()

    for node in ast.walk(menu):
        if not isinstance(node, ast.If):
            continue

        condition = node.test
        if not (
            isinstance(condition, ast.Compare)
            and isinstance(condition.left, ast.Name)
            and condition.left.id == "option"
            and len(condition.ops) == 1
            and isinstance(condition.ops[0], ast.In)
            and len(condition.comparators) == 1
        ):
            continue

        container = condition.comparators[0]
        if isinstance(container, (ast.Set, ast.Tuple, ast.List)):
            values = {
                item.value
                for item in container.elts
                if isinstance(item, ast.Constant)
            }
            assert "12" not in values
            return

    raise AssertionError("Disconnected-option fallback was not found")


def test_option_13_routes_to_verified_learning_command():
    menu = _online_work_menu()

    for node in ast.walk(menu):
        if not isinstance(node, ast.If):
            continue
        condition = node.test
        if not (
            isinstance(condition, ast.Compare)
            and isinstance(condition.left, ast.Name)
            and condition.left.id == "option"
            and len(condition.ops) == 1
            and isinstance(condition.ops[0], ast.Eq)
            and len(condition.comparators) == 1
            and isinstance(condition.comparators[0], ast.Constant)
            and condition.comparators[0].value == "13"
        ):
            continue

        expected = ast.parse(
            'kernel.command_center.execute("verified learning")'
        ).body[0]
        assert any(
            ast.dump(statement) == ast.dump(expected)
            for statement in node.body
        ), "Option 13 must route to verified learning"
        return

    raise AssertionError("Option 13 branch was not found")


def test_option_13_is_not_in_disconnected_fallback():
    menu = _online_work_menu()

    for node in ast.walk(menu):
        if not isinstance(node, ast.If):
            continue
        condition = node.test
        if not (
            isinstance(condition, ast.Compare)
            and isinstance(condition.left, ast.Name)
            and condition.left.id == "option"
            and len(condition.ops) == 1
            and isinstance(condition.ops[0], ast.In)
            and len(condition.comparators) == 1
        ):
            continue

        container = condition.comparators[0]
        if isinstance(container, (ast.Set, ast.Tuple, ast.List)):
            values = {
                item.value
                for item in container.elts
                if isinstance(item, ast.Constant)
            }
            assert "13" not in values
            return

    raise AssertionError("Disconnected-option fallback was not found")


def test_option_14_runs_opportunity_status_then_revenue():
    menu = _online_work_menu()

    for node in ast.walk(menu):
        if not isinstance(node, ast.If):
            continue

        condition = node.test
        if not (
            isinstance(condition, ast.Compare)
            and isinstance(condition.left, ast.Name)
            and condition.left.id == "option"
            and len(condition.ops) == 1
            and isinstance(condition.ops[0], ast.Eq)
            and len(condition.comparators) == 1
            and isinstance(condition.comparators[0], ast.Constant)
            and condition.comparators[0].value == "14"
        ):
            continue

        expected = [
            ast.parse(
                'kernel.command_center.execute("opportunity status")'
            ).body[0],
            ast.parse(
                'kernel.command_center.execute("revenue")'
            ).body[0],
        ]

        actual = [
            statement
            for statement in node.body
            if isinstance(statement, ast.Expr)
            and isinstance(statement.value, ast.Call)
        ]

        assert [ast.dump(statement) for statement in actual] == [
            ast.dump(statement) for statement in expected
        ], "Option 14 must run opportunity status before revenue"
        return

    raise AssertionError("Option 14 branch was not found")


def test_option_15_exits_online_work_menu():
    menu = _online_work_menu()

    for node in ast.walk(menu):
        if not isinstance(node, ast.If):
            continue

        condition = node.test
        if not (
            isinstance(condition, ast.Compare)
            and isinstance(condition.left, ast.Name)
            and condition.left.id == "option"
            and len(condition.ops) == 1
            and isinstance(condition.ops[0], ast.Eq)
            and len(condition.comparators) == 1
            and isinstance(condition.comparators[0], ast.Constant)
            and condition.comparators[0].value == "15"
        ):
            continue

        assert any(
            isinstance(statement, ast.Break)
            for statement in node.body
        ), "Option 15 must exit the menu loop"
        return

    raise AssertionError("Option 15 branch was not found")
