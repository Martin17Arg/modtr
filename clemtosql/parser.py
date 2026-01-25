from .nodes import *

class Parser:
	def __init__(self, tokens):
		self.tokens = tokens
		self.pos = 0

	def peek(self, offset=0):
		if self.pos + offset >= len(self.tokens): return ('EOF', None)
		return self.tokens[self.pos + offset]

	def consume(self):
		token = self.tokens[self.pos]
		self.pos += 1
		return token

	def parse(self):
		return self.parse_expression()

	def parse_expression(self):
		if self.peek()[1] == 'if':
			return self.parse_if()
		return self.parse_or()

	def parse_if(self):
		self.consume() # 'if'
		branches = []
		cond = self.parse_expression()
		self.consume() # 'then'
		res = self.parse_expression()
		branches.append((cond, res))
		
		while self.peek()[1] == 'elseif':
			self.consume()
			cond = self.parse_expression()
			self.consume()
			res = self.parse_expression()
			branches.append((cond, res))
			
		else_part = None
		if self.peek()[1] == 'else':
			self.consume()
			else_part = self.parse_expression()
			
		if self.peek()[1] == 'endif':
			self.consume()
		return IfThenElse(branches, else_part)

	def parse_or(self):
		node = self.parse_and()
		while self.peek()[1] == 'or':
			op = self.consume()[1]
			node = BinOp(node, op, self.parse_and())
		return node

	def parse_and(self):
		node = self.parse_comparison()
		while self.peek()[1] == 'and':
			op = self.consume()[1]
			node = BinOp(node, op, self.parse_comparison())
		return node

	def parse_comparison(self):
		node = self.parse_additive()
		if self.peek()[1] in ('=', '>', '<', '>=', '<=', '/='):
			op = self.consume()[1]
			node = BinOp(node, op, self.parse_additive())
		return node

	def parse_additive(self):
		node = self.parse_multiplicative()
		while self.peek()[1] in ('+', '-', '><'):
			op = self.consume()[1]
			node = BinOp(node, op, self.parse_multiplicative())
		return node

	def parse_multiplicative(self):
		node = self.parse_unary()
		while self.peek()[1] in ('*', '/', 'rem'):
			op = self.consume()[1]
			node = BinOp(node, op, self.parse_unary())
		return node

	def parse_unary(self):
		if self.peek()[1] in ('not', '-'):
			op = self.consume()[1]
			return UnaryOp(op, self.parse_unary())
		return self.parse_primary()

	def parse_primary(self):
		t_type, val = self.peek()
	
		if t_type == 'LBRACKET': 
			self.consume() 
			elements = []
			while self.peek()[0] not in ('RBRACKET','EOF'): 
				elements.append(self.parse_expression())
				if self.peek()[0] == 'OP' and self.peek()[1] == ',': 
					self.consume()
		
			if self.peek()[0] == 'RBRACKET':
				self.consume() # consume ']'
			else:
				raise SyntaxError("Expected ']' after array elements")
			
			return ArrayLiteral(elements)
		
		if t_type == 'LPAREN':
			self.consume()
			node = self.parse_expression()
			self.consume()
			return node

		if t_type == 'NUMBER':
			return Literal(self.consume()[1], 'NUM')
		
		if t_type == 'STRING':
			return Literal(self.consume()[1], 'STR')
		
		if t_type in ('ID', 'KEYWORD'):
			name = self.consume()[1]
			if self.peek()[1] == '(':
				self.consume()
				args = []

				if self.peek()[1] != ')':
					args.append(self.parse_expression())
					while self.peek()[1] == ',':
						self.consume()
						args.append(self.parse_expression())
			
				if self.peek()[1] == ')':
					self.consume() 
					return FunctionCall(name, args)
				else:
					raise SyntaxError(f"Expected ')' after arguments, found {self.peek()[1]}")

			return Literal(name, 'FIELD')
		
		raise SyntaxError(f"Unexpected token: {val}")
