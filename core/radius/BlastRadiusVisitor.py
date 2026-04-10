from pycparser import c_ast  

class BlastRadiusVisitor(c_ast.NodeVisitor):  
    """  
    Walks the ENTIRE AST (including function bodies) to find all references  
    to a given identifier. Every visit_XXX calls generic_visit to keep recursing.  
    """  
  
    def __init__(self, identifier: str):  
        self.identifier = identifier  
        self.references: list[dict] = []  
        self._seen: set[tuple] = set()  
  
    def _record(self, node, context: str):  
        coord = node.coord  
        if coord is None:  
            return  
        key = (coord.file, coord.line)  
        if key in self._seen:  
            return  
        self._seen.add(key)  
        self.references.append({'file': coord.file, 'line': coord.line, 'context': context})  
  
    def visit_ID(self, node):  
        if node.name == self.identifier:  
            self._record(node, 'reference')  
        self.generic_visit(node)  
  
    def visit_IdentifierType(self, node):  
        if self.identifier in node.names:  
            self._record(node, 'type reference')  
        self.generic_visit(node)  
  
    def visit_Struct(self, node):  
        if node.name == self.identifier:  
            self._record(node, 'struct reference')  
        self.generic_visit(node)  
  
    def visit_Enum(self, node):  
        if node.name == self.identifier:  
            self._record(node, 'enum reference')  
        self.generic_visit(node)  
  
    def visit_Union(self, node):  
        if node.name == self.identifier:  
            self._record(node, 'union reference')  
        self.generic_visit(node)  