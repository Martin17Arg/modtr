# clemtosql
def translate_formula(formula_text,known_fields=None):
	try:
		tokens = lexer.tokenize(formula_text,known_fields=None)
		parser_inst = Parser(tokens)
		ast_tree = parser_inst.parse()
		sql = to_sql(ast_tree)
		return sql
	except Exception as e:
		return f"-- ERROR: {e}"

# hnod
def identificar_nodos(nodos,tipo=None):
	if tipo == "terminales" is None: return [n for n in nodos.keys() if nodos[n]["is_terminal"]]
	return [n for n in nodos.keys()]

def nodo_conectado(nodos,nodo,relacion="predecessors"):
	return nodos[nodo][relacion]

def obtener_arbol_dependencias(nodos, node_id, visited=None):
	if visited is None: visited = set()
	if node_id in visited: return {"id": node_id, "loop": True}
	visited.add(node_id)
	preds_list = nodos.get(node_id, {}).get("predecessors", [])

	return { "id": node_id, "predecesores": [obtener_arbol_dependencias(nodos, p, visited.copy()) for p in preds_list] }

def lista_campos(nodos,nodo=None):
	campos = set()
	if nodo: 
		target_nodo = nodos.get(nodo)
		if target_nodo and target_nodo.get("columns"):
			campos.update(tuple(target_nodo["columns"].keys()))
	else:
		for k,v in nodos.items():
			if isinstance(v,dict) and v.get("columns") is not None:
				campos.update(tuple(v["columns"].keys()))
		
	return campos
