#!/usr/bin/python3

import sys
import json

from core.node_logic import lista_campos
from core.file_handler import cargar_nodos

from . import lexer
from .parser import Parser
from .translator import to_sql

def translate_formula(formula_text,known_fields=None):
	try:
		# 1. Lexing
		tokens = lexer.tokenize(formula_text,known_fields=None)
		
		# 2. Parsing
		parser_inst = Parser(tokens)
		ast_tree = parser_inst.parse()
		
		# 3. Translating
		sql = to_sql(ast_tree)
		return sql
	except Exception as e:
		return f"-- ERROR: {e}"

if __name__ == "__main__":

	nodos = cargar_nodos()
	known_fields = lista_campos(nodos)
	
	for line in sys.stdin:
		clean_line = line.strip()
		if clean_line:
			print(translate_formula(clean_line,known_fields=known_fields))
