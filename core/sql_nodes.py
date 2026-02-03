import re
from core.file_handler import cargar_nodos
from core.node_logic import lista_campos
from clemtosql.main import translate_formula

#nodos_completo = cargar_nodos()
#campos_ruta = lista_campos(nodos_completo)

class SQLNode:
	def __init__(self,ns,all_nodes_dict):
		self.id = ns.get("node_id")
		self.all_nodes_dict = all_nodes_dict
		self.type = ns.get("node_type")
		self.fields = ns.get("columns",{})
		self.label = ns.get("node_label")
		self.properties = ns.get("properties",{})
		
		self.predecessors = ns.get("predecessors",[])
		self.succesors = ns.get("succesors",[])

		if ns.get("is_terminal") == "True":
			self.posicion = "terminal"
		elif ns.get("is_initial") == "True":
			self.posicion = "inicial"
		else:
			self.posicion = "intermedio"

		self.nombre_cte = f'cte_{self.id}'
		self.ORDER_MAP = {"Descending": "DESC", "Ascending":"ASC"}

		# ChildNodes para Supernodo
		self.child_nodes = [ node_data for node_data in self.all_nodes_dict.values() if node_data.get("parent") == self.id ]

	def get_comment(self):
		"""Comentario sobre el nodo"""
		return f"/* NODE: {self.label} | TYPE: {self.type} | ID: {self.id} */"

	def str_to_list(self,string):
		return string.strip("[]").split(",")

	def parse_composite_fields(self,string):
		delim = "], ["

		list_1 = list()
		list_2 = list()
		list_1 = string[2:-2].split(delim) #["k1,[f1,f2,...]","k2,[f3,f4,...]",...]

		for i in list_1:
			list_aux = list(map(lambda x:x.strip().replace("[",""),i.strip("[]").split(",")))
			list_2.append(list_aux)

		return list_2

	def parse_sort_fields(self,string):
		# [[f1,Descending],[f2,Ascending],...]
		list_sort = string[1:-1].split("], [")
		list_1 = list()
		for l in list_sort:
			list_aux = l[1:-1].split(",")
			list_1.append(f'{list_aux[0]} {self.ORDER_MAP[list_aux[1].strip()]}')

		order_by_clause = list_1
		print(order_by_clause)
		return order_by_clause

	def to_sql(self):
		from core.stream import Stream

		internal_data = { nid: ndata for nid, ndata in self.all_nodes_dict.items() if ndata.get("parent") == self.id }
		
		internal_stream = Stream(internal_data)
		return internal_stream.to_sql()

# SOURCE NODES
class DatabaseNode(SQLNode):
	def __init__(self,ns):
		super().__init__(ns)
		self.mode = ns["properties"]["mode"] # Table | Query
		self.query = ns["properties"].get("query","").encode('latin-1').decode('utf-8')
		self.tablename = ns["properties"].get("tablename","")
		self.anotaciones = ns["properties"].get("annotation","")

		query_lower = self.query.lower()
		clean_query = re.sub(r'/\*.*?\*/', '', query_lower, flags=re.DOTALL)
		clean_query = re.sub(r'--.*$', '', clean_query, flags=re.MULTILINE)
		
		PROCEDURE_PATTERN = r"\b(into|create|drop|insert|update|delete|truncate)\b|;"
		self.procedure = bool(re.search(PROCEDURE_PATTERN, clean_query, re.IGNORECASE))
	
	def to_sql(self):
		comment = f"-- {self.anotaciones.strip()}\n" if self.anotaciones.strip() else ""
		if self.mode == "Query":
			sql_query = self.query if self.procedure == True else self.query.replace(";","")
		else:
			campos = ",\n".join(self.fields.keys()) if len(self.fields.keys()) != 0 else "*"
			sql_query = f'SELECT {campos} FROM {self.tablename}'
		return f'{comment}{sql_query}'

class ImportFileNode(SQLNode):
	def __init__(self,ns):
		super().__init__(ns)
		self.filename = ns["properties"].get("full_filename","").encode('latin-1').decode('utf-8')
		
	def to_sql(self):
		filename = self.filename
		return f'/* Full filename: \n{filename}\n*/'

# RECORD OPERATIONS
class AggregateNode(SQLNode):
	def __init__(self,ns):
		super().__init__(ns)
		self.source = self.predecessors[0]
		self.keys = self.str_to_list(ns["properties"].get("keys")) 
		self.aggregates = self.properties.get("aggregates")
		self.add_as = self.properties.get("add_as",None)
		self.include_count = self.properties.get("inc_record_count")
		self.count_field = self.properties.get("count_field")

		self.nombre_cte_source = f'cte_{self.source}'

	def field_name(self,field,agg_fn):
		if self.add_as 	 == "Suffix": return f'{field}_{agg_fn}'
		elif self.add_as == "Prefix": return f'{agg_fn}_{field}'
		else: return field
		
	def to_sql(self):
		map_agg = {
			"Min": 	"MIN",
			"Max": 	"MAX",
			"Sum": 	"SUM",
			"Mean": "AVG",
		}

		select_list = [k for k in self.keys]
		for field,agg_val in self.aggregates.items():
			agg_fns = self.str_to_list(agg_val)
			for agg_fn in agg_fns:
				sql_agg_fn = map_agg.get(agg_fn,"")
				alias = self.field_name(field,agg_fn)
				select_list.append(f'{sql_agg_fn}({field}) AS {alias}')
	
		if self.include_count:
			select_list.append(f'COUNT(1) AS {self.count_field}')

			select_list_joined = ",".join(select_list)
			return f'SELECT {select_list_joined} FROM {self.nombre_cte_source} GROUP BY {",".join(self.keys)}'

class AppendNode(SQLNode):
	def __init__(self,ns):
		super().__init__(ns)
		self.sources = self.predecessors
		self.tipo_union = self.properties.get("match_by")

	def to_sql(self):
		campos = ",".join(self.fields)
		union = " UNION ALL BY NAME " if self.tipo_union == "Name" else " UNION ALL "
		select_tablas = map(lambda t:f'(SELECT * FROM {t})',self.sources)
		tablas_unidas = union.join(select_tablas)
		
		sql_query = f'SELECT {campos} FROM ({tablas_unidas})'
		return sql_query

class DistinctNode(SQLNode):
	def __init__(self,ns):
		super().__init__(ns)
		self.mode = self.properties.get("mode","")
		self.partition_fields = self.properties.get("grouping_fields")
		self.sort_fields = self.properties.get("sort_keys")
		self.composite = self.properties.get("composite_values",self.properties.get("composite_value"))
		self.inc_record_count = self.properties.get("inc_record_count")
		self.count_field = self.properties.get("count_field")
		self.source = self.predecessors[0]

		self.WINDOW_FUNCTIONS_MAP = { "First": "FIRST_VALUE", "Last": "LAST VALUE", "Total": "SUM", "Average": "AVG", "Min": "MIN", "Max": "MAX", "Earliest": "MIN", "Latest": "MAX", "FirstAlpha": "MIN", "LastAlpha": "MAX" } 	
		
		self.field_and_functions = self.parse_composite_fields(self.composite)
		self.order_by_clause = self.parse_sort_fields(self.sort_fields)		
		self.partition_by_clause = self.partition_fields.strip("[]")
		if self.inc_record_count == "True":
			self.count = f'COUNT(1) OVER(PARTITION BY {self.partition_by_clause} ORDER BY {",".join(self.order_by_clause)}) AS {self.count_field}'
		self.nombre_cte_source = f'cte_{self.source}'
		self.qualify = f'QUALIFY ROW_NUMBER() OVER(PARTITION BY {self.partition_by_clause} ORDER BY {",".join(self.order_by_clause)}) {"> 1" if self.mode == "Discard" else "= 1"}'
		
			
	def to_sql(self):
		select = list()
		for g in self.field_and_functions:
			field = g[0]
			for fun in g[1:]:
				select.append(f'{self.WINDOW_FUNCTIONS_MAP[fun]}({field}) OVER(PARTITION BY {self.partition_by_clause} ORDER BY {",".join(self.order_by_clause)}) AS {field}')

		if self.inc_record_count == "True": select.append(self.count)

		sql_query = f'SELECT {",".join(select)} FROM {self.nombre_cte_source} {self.qualify}'

		return sql_query

class MergeNode(SQLNode):
	def __init__(self,ns):
		super().__init__(ns)
		self.method = self.properties.get("method","Keys")
		self.from_ = self.properties.get("primary_dataset","1")		

		if self.from_ == "2":
			self.primary_node_id = self.predecessors[1] 
			self.secondary_node_id = self.predecessors[0]
			self.campos_primarios = self.campos_predecesores(1)
			self.campos_secundarios = self.campos_predecesores(0)
		else: # se asume FROM para primer nodo predecesor
			self.primary_node_id = self.predecessors[0] 
			self.secondary_node_id = self.predecessors[1]
			self.campos_primarios = self.campos_predecesores(0)
			self.campos_secundarios = self.campos_predecesores(1)
		
		self.left_source = f"cte_{self.primary_node_id}"
		self.right_source = f"cte_{self.secondary_node_id}"
		
		if self.method == "Keys": 
			self.keys = self.str_to_list(self.properties.get("key_fields","[]"))
			self.condition = " AND ".join(list(map(lambda x:f't1.{x.strip()} = t2.{x.strip()}',self.keys)))
		elif self.method == "Condition": self.condition = self.properties.get("condition","")

		self.campos = self.fields
		
		self.JOINS = {
			"Inner": "INNER JOIN",
			"PartialOuter": "LEFT JOIN",
			"FullOuter": "FULL JOIN"
		}
		
		self.join = self.properties.get("join")
		self.join_type = self.JOINS.get(self.join,"INNER JOIN")

	def campos_predecesores(self,pred=0):
		campos_predecesor = list(self.all_nodes_dict[self.predecessors[pred]]["columns"].keys())
		return campos_predecesor

	def to_sql(self):
		campos = list()
		for c in self.fields:
			c = c.strip()
			if self.method == "Keys" and c in self.keys:
				campos.append(c)
			elif c in self.campos_primarios:
				campos.append(f't1.{c}')	
			elif c in self.campos_secundarios:
				campos.append(f't2.{c}')	
			else:
				campos.append(c)

		select_fields = ",".join(campos)
		on_clause = self.condition
		
		return f'SELECT {select_fields} FROM {self.left_source} AS t1 {self.join_type} {self.right_source} AS t2 ON {on_clause}'

class SelectNode(SQLNode):
	def __init__(self,ns):
		super().__init__(ns)
		self.mode = self.properties.get("mode") # Include | Discardo
		self.condition_raw = self.properties.get("condition","") # CLEM
		self.condition = translate_formula(self.properties.get("condition")) if self.condition_raw != "" else None # CLEM to SQL
		self.not_ = "NOT " if self.mode == "Discard" else ""

	def to_sql(self):
		if self.condition_raw == "":
			sql_query = f'SELECT {",".join(self.fields)} FROM cte_{self.predecessors[0]}'
		else:
			sql_query = f'SELECT {",".join(self.fields)} FROM cte_{self.predecessors[0]} WHERE {self.not_}{self.condition}'
		return sql_query

class SortNode(SQLNode):
	def __init__(self,ns):
		super().__init__(ns)
		self.default_ascending = self.properties.get("default_ascending")
		self.default = "ASC" if self.default_ascending == "True" else "DESC"
		self.keys = self.parse_sort_fields(self.properties.get("keys"))	
		self.nombre_cte_pred = f'cte_{self.predecessors[0]}'

		

	def to_sql(self):
		sql_query = f'SELECT {",".join(self.fields)} FROM {self.nombre_cte_pred} ORDER BY {",".join(self.keys)}' 

class DeriveNode(SQLNode):
	def __init__(self,ns):
		super().__init__(ns)
		self.mode = self.properties.get("mode") # Single | Multiple
		self.type = self.properties.get("result_type") # Formula | Flag | Set | State | Count | Conditional
		self.source = self.predecessors[0]

		# Multiple:
		if self.mode == "Multiple":
			self.fields = self.str_to_list(self.properties.get("fields","[]"))
			self.add_as = self.properties.get("add_as","Suffix")
			self.extension = self.properties.get("name_extension","")
			clem_formula = self.properties.get("formula_expr")
			self.formula = translate_formula(clem_formula)
		else:
			self.new_name = self.properties.get("new_name",self.label)

		if self.type == "Formula":
			clem_formula = self.properties.get("formula_expr")
			self.formula = translate_formula(clem_formula)

		elif self.type == "Flag":
			self.flag_true = self.properties.get("flag_true")
			self.flag_false = self.properties.get("flag_false")
			self.flag_expr = translate_formula(self.properties.get("flag_expr"))

		elif self.type == "Conditional":
			self.cond_if_cond 	= translate_formula(self.properties.get("cond_if_cond"))
			self.cond_then_expr	= translate_formula(self.properties.get("cond_then_expr"))
			self.cond_else_expr = translate_formula(self.properties.get("cond_else_expr"))

		elif self.type == "Count":
			self.count_initial_val = int(self.properties.get("count_initial_value","0"))
			self.count_inc_condition = translate_formula(self.properties.get("count_inc_condition","True"))
			self.count_inc_expression = translate_formula(self.properties.get("count_inc_condition","1"))
			self.count_reset_condition = translate_formula(self.properties.get("count_inc_condition","False"))

	def new_name_for_multiple(self,field):
		if self.add_as == "Suffix": return f'{field}_{self.extension}'
		else: return f'{self.extension}_{field}'

	def to_sql(self):
		
		#Formula + Multiple (multiple es solo con formula)
		if self.mode == "Multiple": # No testeado	
			fields_text = list()
			for f in self.fields:
				fe = new_name_for_multiple(f)
				fields_text.append(f'{self.formula.replace("@FIELD",f)} AS {self.fe}')

			sql_query = f'SELECT o.*,{",".join(fields_text)} FROM cte_{self_source} o'
		#Formula + Single || Set
		elif self.type == "Formula" and self.mode == "Single" or self.type == "Set":	
			# SELECT o.*,{formula_sql} AS {new_name} FROM cte_source o
			sql_query = f'SELECT o.*, {self.formula} AS {self.new_name} FROM cte_{self.source} o'
		#Flag
		elif self.type == "Flag":
			sql_query = f'IF({self.flag_expr},{self.flag_true},{self.flag_false}) AS {self.new_name}'
		#Conditional
		elif self.type == "Conditional":
			sql_query = f'IF({self.cond_if_cond},{self.cond_then_expr},{self.cond_else_expr}) AS {self.new_name}'
		#Count
		elif self.type == "Count":
			sql_query = f'WITH group_ids AS (SELECT o.*,SUM(IF({self.count_reset_cond},1,0)) OVER (ORDER BY (SELECT NULL) ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS island_id FROM cte_{self.source}) SELECT * EXCEPT(island_id), SUM(CASE WHEN {self.count_inc_condition} THEN {self.count_inc_expression} ELSE 0 END) OVER (PARTITION BY island_id ORDER BY ROW_NUMBER()) + {self.count_initial_val} as {self.new_name} FROM group_ids'
		else :sql_query = None

		return sql_query

class FillerNode(SQLNode):
	def __init__(self,ns):
		super().__init__(ns)
		self.mode = self.properties.get("replace_mode") # Always |  Conditional | Blank | Null | BlankAndNull
		self.fields = self.str_to_list(self.properties.get("fields")) 
		self.condition = translate_formula(self.properties.get("condition",""))
		self.replace_with = translate_formula(self.properties.get("replace_with",""))
		self.source = self.predecessors[0]

	def to_sql(self):
		if self.mode == "Always":
			fields_str = [f'{self.replace_with} AS {f}' for f in self.fields]
		elif self.mode == "Conditional":
			fields_str = [f'IF({self.condition},{self.replace_with},{f}) AS {f}' for f in self.fields]
		elif self.mode == "BlankAndNull":
			fields_str = [f'IF({f} IS NULL OR {f} = "",{self.replace_with},{f}) AS {f}' for f in self.fields]
		elif self.mode == "Blank":
			fields_str = [f'IF({f} = "",{self.replace_with},{f}) AS {f}' for f in self.fields]
		elif self.mode == "Null":
			fields_str = [f'IFNULL({f},{self.replace_with}) AS {f}' for f in self.fields]
		else:
			return None

		sql_query = f'SELECT o.*,{",".join(fields_str)} FROM cte_{self.source} o'
		return sql_query

class FilterNode(SQLNode):
	def __init__(self,ns):
		super().__init__(ns)
		self.default_include = self.properties.get("default_include","True") # True -> Incluir campos no listados
		self.new_name = self.properties.get("new_name",{})
		self.include = self.properties.get("new_name",{})
		self.source = self.predecessors[0]

	def to_sql(self):
		fields_excluded = set()
		fields_included = set()
		fields_renamed = list()
		# self.fields: Columnas de salida

		# Campos incluidos por defecto
		if self.default_include == "True":
			fields_renamed = [f for f in self.new_name.keys()]
			fields_excluded = {f for f,inc in self.include.items() if str(inc) == "False" or f in fields_renamed}

			if len(fields_excluded) == 0: 
				sql_query = f'SELECT * FROM cte_{self.source}'
			else: 
				sql_query = f'SELECT * EXCEPT({",".join(fields_excluded)}) FROM cte_{self.source}'
		
		# Campos excluidos por defecto (self.default_include == False)
		else:  
			for f,inc in self.include.items():
				if str(inc) == "True" and f not in self.new_names.keys(): fields_included.add(f)
			
			for old_name,new_name in self.new_name.items(): field_included.add(f'{old_name} AS {new_name}')

			sql_query = f'SELECT {",".join(fields_included)} FROM cte_{self.source}'

		return sql_query

class SuperNode(SQLNode):
	def __init__(self, ns, all_nodes_dict):
		super().__init__(ns, all_nodes_dict)
		
		self.child_nodes_data = { nid: ndata for nid, ndata in all_nodes_dict.items() if ndata.get("parent") == self.id }
		self.external_source = self.predecessors[0] if self.predecessors else None

	def get_comment(self):
		child_labels = [data.get("node_label", "Unnamed") for data in self.child_nodes_data.values()]
		children_str = ", ".join(child_labels[:5])
		if len(child_labels) > 5:
			children_str += "..."

		return (
			f"/* \n"
			f" * SUPERNODE: {self.label} (ID: {self.id})\n"
			f" * ----------------------------------------\n"
			f" * INTERNAL NODES: {children_str}\n"
			f" */"
		)

	def to_sql(self):
		from core.stream import Stream

		if not self.child_nodes_data:
			return f"/* SuperNode {self.id} has no children. Returning source. */\n" \
				   f"SELECT * FROM cte_{self.external_source}"

		# 1. Create the internal stream
		internal_stream = Stream(self.child_nodes_data)
		
		# 2. Get the topological execution order of internal nodes
		internal_order = internal_stream.get_execution_order()
		
		# 3. Identify the entry point of the SuperNode
		# The first node in the internal stream must read from the external source
		entry_node_id = internal_order[0]
		entry_node = internal_stream.nodes[entry_node_id]
		
		# Override its source name to point to the CTE outside this SuperNode
		if hasattr(entry_node, 'source'):
			entry_node.nombre_cte_source = f"cte_{self.external_source}"
		elif hasattr(entry_node, 'nombre_cte_source'):
			 entry_node.nombre_cte_source = f"cte_{self.external_source}"

		# 4. Generate the internal SQL CTEs
		internal_ctes = []
		for nid in internal_order:
			node = internal_stream.nodes[nid]
			sql_body = node.to_sql()
			if sql_body:
				comment = node.get_comment()
				internal_ctes.append(f"{comment}\n{node.nombre_cte} AS (\n{sql_body}\n)")

		# 5. Link the SuperNode result
		# The external stream expects 'cte_{self.id}' to exist.
		# We create a final 'alias' CTE that points to the last internal node.
		last_internal_id = internal_order[-1]
		last_internal_cte = internal_stream.nodes[last_internal_id].nombre_cte
		
		alias_cte = f"{self.nombre_cte} AS (SELECT * FROM {last_internal_cte})"
		internal_ctes.append(alias_cte)

		return ",\n\n".join(internal_ctes)	
