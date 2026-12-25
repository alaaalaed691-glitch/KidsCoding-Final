from ast_engine import ASTEngine
import json

def analyze_blockly(root):
    blocks = []

    def tag(element):
        return element.tag.rsplit('}', 1)[-1]

    def value(block, name):
        for item in block:
            if tag(item) == 'value' and item.get('name') == name:
                for kind in ('block', 'shadow'):
                    for child in item:
                        if tag(child) == kind:
                            return child
        return None

    def field(block, name):
        for item in block:
            if tag(item) == 'field' and item.get('name') == name:
                return item.text
        return None

    for block in root.iter():
        if tag(block) != 'block':
            continue

        kind = block.get('type')

        if kind == 'controls_whileUntil':
            condition = value(block, 'BOOL')
            blocks.append({
                'type': 'loop',
                'condition': 'connected' if condition is not None else None
            })

        elif kind == 'controls_repeat_ext':
            times = value(block, 'TIMES')
            count = None

            if times is not None and times.get('type') == 'math_number':
                try:
                    count = float(field(times, 'NUM'))
                except (ValueError, TypeError):
                    pass

            blocks.append({
                'type': 'loop',
                'iterations': count,
                'condition': 'connected' if times is not None else None,
                'has_exit': times is not None
            })

        elif kind == 'controls_if':
            condition = value(block, 'IF0')
            blocks.append({
                'type': 'if',
                'condition': 'connected' if condition is not None else None
            })

        elif kind == 'text_print':
            content = value(block, 'TEXT')
            blocks.append({
                'type': 'print',
                'text': 'connected' if content is not None else None
            })

        elif kind == 'variables_set':
            blocks.append({
                'type': 'variable',
                'name': field(block, 'VAR')
            })

    result = ASTEngine().process(
        json.dumps({'blocks': blocks})
    )

    if not result['success']:
        raise ValueError('تعذر تحليل بنية الكتل.')

    return list(dict.fromkeys(result['analysis']['issues']))
