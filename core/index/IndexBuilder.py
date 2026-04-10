from pycparser import c_ast, c_generator  
from core.index.helper import unwrap_to_type

class IndexBuilder(c_ast.NodeVisitor):  
    """  
    Walks top-level declarations of a FileAST and builds a definition index.  
    Does NOT recurse into function bodies — definitions only.  
    """  
  
    def __init__(self):  
        self._gen = c_generator.CGenerator()  
        self.index: dict[str, list[dict]] = {}  
        self._seen: set[tuple] = set()  
  
    def _add(self, name: str, kind: str, node):  
        if name is None:  
            return  
        coord = node.coord  
        file_ = coord.file if coord else '<unknown>'  
        line_ = coord.line if coord else 0  
        key = (name, file_, line_)  
        if key in self._seen:  
            return  
        self._seen.add(key)  
        code = self._gen.visit(node)  
        self.index.setdefault(name, []).append(  
            {'kind': kind, 'code': code, 'file': file_, 'line': line_}  
        )  
  
    def _check_inner(self, type_node):  
        inner = unwrap_to_type(type_node)  
        if inner is None:  
            return  
        if inner.name:  
            self._add(inner.name, type(inner).__name__.lower(), inner)  
        if isinstance(inner, c_ast.Enum) and inner.values:  
            for enumerator in inner.values.enumerators:  
                self._add(enumerator.name, 'enumerator', inner)  
  
    def visit_FuncDef(self, node):  
        self._add(node.decl.name, 'function', node)  
        # No generic_visit — do not descend into the function body  
  
    def visit_Decl(self, node):  
        if node.name:  
            self._add(node.name, 'declaration', node)  
        self._check_inner(node.type)  
  
    def visit_Typedef(self, node):  
        self._add(node.name, 'typedef', node)  
        self._check_inner(node.type)  