from pycparser import c_ast
  
def unwrap_to_type(node):  
    """Walk the type chain to find the first Struct / Enum / Union node."""  
    while node is not None:  
        if isinstance(node, (c_ast.Struct, c_ast.Enum, c_ast.Union)):  
            return node  
        node = getattr(node, 'type', None)  
    return None  