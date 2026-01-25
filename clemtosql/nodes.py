class Node: pass

class BinOp(Node):
	def __init__(self, left, op, right):
		self.left = left
		self.op = op
		self.right = right

class UnaryOp(Node):
	def __init__(self, op, expr):
		self.op = op
		self.expr = expr

class Literal(Node):
	def __init__(self, value, type):
		self.value = value
		self.type = type # 'FIELD', 'STR', or 'NUM'

class ArrayLiteral(Node):
    def __init__(self, elements):
        self.elements = elements

class IfThenElse(Node):
	def __init__(self, branches, else_part):
		self.branches = branches # List of (cond, result)
		self.else_part = else_part

class FunctionCall(Node):
	def __init__(self, name, args):
		self.name = name
		self.args = args
