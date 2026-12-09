"""Typed GUI values and source-preserving edits of Python configuration files."""
import ast
import math
from pprint import pformat

from VP_Config_Resources import FIELD_DEFINITIONS


def parse_fork_value(name, text):
    definition = FIELD_DEFINITIONS[name]
    text = str(text).strip()
    kind = definition['type']
    if kind == 'optional_int':
        if text.lower() in ('', 'auto', 'automatic', 'none', 'automatic (n - 2)'):
            return None
        try:
            value = int(text)
        except ValueError as error:
            raise ValueError(name + ': enter Automatic or a positive integer') from error
        if not definition['min'] <= value <= definition['max']:
            raise ValueError(name + ': enter Automatic or a positive integer')
        return value
    if kind == 'choice':
        if text not in definition['choices']:
            raise ValueError(name + ': select one of ' + ', '.join(definition['choices']))
        return None if name == 'INPUT_BUILD' and text == 'From input file metadata' else text
    if kind == 'float':
        try:
            value = float(text)
        except ValueError as error:
            raise ValueError(name + ': enter a positive finite number') from error
        if not math.isfinite(value) or value <= 0:
            raise ValueError(name + ': enter a positive finite number')
        return value
    if kind == 'int_spin':
        try:
            value = int(text)
        except ValueError as error:
            raise ValueError(name + ': enter an integer') from error
        if not definition['min'] <= value <= definition['max']:
            raise ValueError(name + ': value outside the allowed range')
        return value
    if kind == 'mapping':
        try:
            mapping = ast.literal_eval(text or '{}')
        except (ValueError, SyntaxError) as error:
            raise ValueError(name + ': enter a Python dictionary, for example {}') from error
        if not isinstance(mapping, dict):
            raise ValueError(name + ': enter a Python dictionary')
        for key, value in mapping.items():
            if not isinstance(key, str) or not key.strip():
                raise ValueError(name + ': dictionary keys must be nonempty names')
            if name == 'BUILD_MARKERS':
                if (not isinstance(value, (tuple, list)) or len(value) != 2
                        or any(type(number) is not int for number in value)
                        or not 1 <= value[0] <= 23 or value[1] <= 0):
                    raise ValueError(name + ': use (chromosome 1-23, positive bp) for each marker')
            elif not isinstance(value, str) or not value.strip():
                raise ValueError(name + ': dictionary values must be nonempty text')
        return mapping
    raise ValueError('Unsupported configuration field: ' + name)


def display_fork_value(name, value):
    if FIELD_DEFINITIONS[name]['type'] == 'optional_int' and value is None:
        text = 'Automatic (N - 2)'
    elif name == 'INPUT_BUILD' and value is None:
        text = 'From input file metadata'
    elif FIELD_DEFINITIONS[name]['type'] == 'mapping':
        text = pformat(value, width=65, sort_dicts=False)
    else:
        text = str(value)
    parse_fork_value(name, text)
    return text


def update_assignments(source, values):
    """Replace complete values, keeping comments and unrelated assignments."""
    tree = ast.parse(source)
    lines = source.splitlines(keepends=True)
    starts = [0]
    for line in lines:
        starts.append(starts[-1] + len(line))

    def offset(line, column):
        # AST columns count UTF-8 bytes, whereas string slicing counts characters.
        return starts[line-1] + len(lines[line-1].encode('utf-8')[:column].decode('utf-8'))

    edits, found = [], set()
    for node in tree.body:
        if isinstance(node, ast.Assign):
            targets = node.targets
        elif isinstance(node, ast.AnnAssign):
            targets = [node.target]
        else:
            continue
        names = [target.id for target in targets if isinstance(target, ast.Name) and target.id in values]
        if not names:
            continue
        if len(targets) != 1:
            raise ValueError('Use a separate assignment for ' + names[0])
        name = names[0]
        expression = node.value
        if expression is None:
            continue
        assert expression.end_lineno is not None and expression.end_col_offset is not None
        edits.append((offset(expression.lineno, expression.col_offset),
                      offset(expression.end_lineno, expression.end_col_offset), repr(values[name])))
        found.add(name)
    for start, end, replacement in sorted(edits, reverse=True):
        source = source[:start] + replacement + source[end:]
    missing = [name for name in values if name not in found]
    if missing:
        source += ('\n' if source and not source.endswith('\n') else '')
        source += '\n# Settings added by the configuration editor.\n'
        source += ''.join(f'{name} = {values[name]!r}\n' for name in missing)
    ast.parse(source)
    return source
