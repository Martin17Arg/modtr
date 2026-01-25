import sys
import re
import json

TOKEN_SPEC = [
	('NUMBER', 	r'\d+(\.\d*)?'),
	('STRING', 	r"'(?:''|[^'])*'|\"[^\"]*\""),
	('COMMENT',	r'#.*?(?=\\n|\n|$)'), 
	('ID',      r'[a-zA-Z_@][a-zA-Z0-9_]*'),
	('OP',	   	r'\*\*|><|>=|<=|/=|[+\-*/><=,]'),
	('LPAREN',  r'\('),
	('RPAREN',  r'\)'),
	('LBRACKET',r'\['),
	('RBRACKET',r'\]'),
	('WS',	   	r'(?:\s|\\r|\\n|\\t)+'), 
	('MISC',	r'.'),
]

KEYWORDS = ['if', 'then', 'else', 'elseif', 'endif', 'and', 'or', 'not']

def tokenize(code,known_fields=None):

	try:
		code = bytes(code, "utf-8").decode("unicode_escape").encode("latin1").decode("utf-8")
	except:
		pass

	tokens = []
	regex = '|'.join(f'(?P<{name}>{pattern})' for name, pattern in TOKEN_SPEC)
	
	for mo in re.finditer(regex, code):
		kind = mo.lastgroup
		val = mo.group()
		
		if kind in ('WS', 'COMMENT'):
			continue
		
		if kind == 'STRING' and known_fields:
			content = val[1:-1]
			if content in known_fields:
				kind = 'ID'
				
		if kind == 'ID':
			if val.lower() in KEYWORDS:
				kind = 'KEYWORD'
		
		tokens.append((kind, val))
	
	tokens.append(('EOF', None))
	return tokens

if __name__ == "__main__":
	for line in sys.stdin:
		line = line.strip()
		print(tokenize(line))
