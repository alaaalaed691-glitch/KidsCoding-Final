import json
from typing import List, Dict, Any, Optional
from enum import Enum
from dataclasses import dataclass, field


class NodeType(Enum):
    LOOP = "loop"
    IF = "if"
    PRINT = "print"
    VARIABLE = "variable"
    ROOT = "root"


@dataclass
class ASTNode:
    node_type: NodeType = NodeType.ROOT
    children: List['ASTNode'] = field(default_factory=list)

    def add_child(self, child: 'ASTNode') -> None:
        self.children.append(child)


@dataclass
class LoopNode(ASTNode):
    iterations: Optional[int] = None
    condition: Optional[str] = None
    has_exit: bool = False

    def __post_init__(self):
        self.node_type = NodeType.LOOP


@dataclass
class IfNode(ASTNode):
    condition: Optional[str] = None
    has_else: bool = False

    def __post_init__(self):
        self.node_type = NodeType.IF


@dataclass
class PrintNode(ASTNode):
    output: Optional[str] = None
    references_variable: Optional[str] = None

    def __post_init__(self):
        self.node_type = NodeType.PRINT


@dataclass
class VariableNode(ASTNode):
    var_name: Optional[str] = None

    def __post_init__(self):
        self.node_type = NodeType.VARIABLE


class ASTParser:

    def parse(self, code_json: str) -> ASTNode:
        try:
            data = json.loads(code_json)
            blocks = data.get("blocks", [])

            root = ASTNode(node_type=NodeType.ROOT)

            for block in blocks:
                node = self._parse_block(block)

                if node:
                    root.add_child(node)

            return root

        except json.JSONDecodeError as e:
            raise ValueError(f"خطأ في تحليل JSON: {str(e)}")

        except Exception as e:
            raise ValueError(f"خطأ في بناء AST: {str(e)}")

    def _parse_block(
        self, block: Dict[str, Any]
    ) -> Optional[ASTNode]:

        block_type = block.get("type")

        if block_type == "loop":
            return self._parse_loop(block)

        elif block_type == "if":
            return self._parse_if(block)

        elif block_type == "print":
            return self._parse_print(block)

        elif block_type == "variable":
            return self._parse_variable(block)

        return None

    def _parse_loop(self, block: Dict[str, Any]) -> LoopNode:
        node = LoopNode()

        node.iterations = block.get("iterations")
        node.condition = block.get("condition")

        for body_block in block.get("body", []):
            child = self._parse_block(body_block)

            if child:
                node.add_child(child)

        node.has_exit = (
            block.get("has_exit", False)
            or node.condition is not None
        )

        return node

    def _parse_if(self, block: Dict[str, Any]) -> IfNode:
        node = IfNode()

        node.condition = block.get("condition")
        node.has_else = bool(block.get("else_body", []))

        for body_block in block.get("body", []):
            child = self._parse_block(body_block)

            if child:
                node.add_child(child)

        return node

    def _parse_print(self, block: Dict[str, Any]) -> PrintNode:
        node = PrintNode()

        node.output = block.get("text")
        node.references_variable = block.get("references_variable")

        return node

    def _parse_variable(
        self, block: Dict[str, Any]
    ) -> VariableNode:

        node = VariableNode()
        node.var_name = block.get("name")

        return node


class ASTAnalyzer:

    def __init__(self, ast_root: ASTNode):
        self.root = ast_root

        self.loop_issues = []
        self.if_issues = []
        self.print_issues = []
        self.variable_issues = []

    def analyze(self) -> Dict[str, Any]:
        self._traverse_tree(self.root)

        return {
            "issues": (
                self.loop_issues
                + self.if_issues
                + self.print_issues
                + self.variable_issues
            )
        }

    def _traverse_tree(self, node: ASTNode) -> None:

        if isinstance(node, LoopNode):
            self._analyze_loop(node)

        elif isinstance(node, IfNode):
            self._analyze_if(node)

        elif isinstance(node, PrintNode):
            self._analyze_print(node)

        elif isinstance(node, VariableNode):
            self._analyze_variable(node)

        for child in node.children:
            self._traverse_tree(child)

    def _analyze_loop(self, node: LoopNode) -> None:

        if node.iterations is None and node.condition is None:
            self.loop_issues.append(
                "❌ حلقة بدون عدد تكرار أو شرط (حلقة لا نهائية محتملة)"
            )

        if node.iterations == 0:
            self.loop_issues.append(
                "⚠️ الحلقة لن تنفذ (عدد التكرارات = 0)"
            )

        if not node.has_exit and node.condition is None:
            self.loop_issues.append(
                "⚠️ حلقة بدون طريقة محددة للخروج"
            )

    def _analyze_if(self, node: IfNode) -> None:

        if node.condition is None or node.condition == "":
            self.if_issues.append(
                "❌ شرط فارغ في كتلة if"
            )

        if len(node.children) == 0 and node.has_else:
            self.if_issues.append(
                "⚠️ كتلة if فارغة"
            )

    def _analyze_print(self, node: PrintNode) -> None:

        if node.output is None and node.references_variable is None:
            self.print_issues.append(
                "⚠️ طباعة بدون محتوى"
            )

    def _analyze_variable(self, node: VariableNode) -> None:

        if not node.var_name:
            self.variable_issues.append(
                "❌ متغير بدون اسم"
            )


class ASTEngine:

    def __init__(self):
        self.parser = ASTParser()

    def process(self, code_json: str) -> Dict[str, Any]:
        try:
            ast_root = self.parser.parse(code_json)

            analyzer = ASTAnalyzer(ast_root)
            analysis = analyzer.analyze()

            return {
                "success": True,
                "analysis": analysis
            }

        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "analysis": None
            }