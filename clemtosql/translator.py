import re
from .nodes import *

PRECEDENCE = {
	'or': 1, 'and': 2, '=': 3, '>': 3, '<': 3, '>=': 3, '<=': 3, '/=': 3,
	'+': 4, '-': 4, '><': 4, '*': 5, '/': 5, 'rem': 5, 'not': 6, 'unary_-': 6
}

def to_sql(node, parent_prec=0):
	if isinstance(node, Literal):
		if node.type == 'FIELD':

			name = node.value.strip("'\"")
			name_lower = node.value.strip("'\"").lower()
			
			if name_lower == 'undef': 			return "NULL"
			if name_lower == 'true':  			return "TRUE"
			if name_lower == 'false': 			return "FALSE"
			if name_lower == '@today': 			return "CURRENT_DATE()"
			if name_lower == '@now': 			return "CURRENT_TIMESTAMP()"
			if name_lower == '@null':			return "NULL"
			if name_lower == 'datetime_now': 	return "CURRENT_DATE()"
			
			# reemplazar en la iteracion
			if name_lower == '@field':			return "@FIELD"

			return name if re.match(r'^[a-zA-Z_][a-zA-Z0-9_]*$', name) else f"`{name}`"

		return node.value

	if isinstance(node, BinOp):
		# CONTEXTUAL PROMOTION: 
		# If adding/subtracting, treat single-quoted strings as Fields
		if node.op in ('+', '-', '*', '/', 'rem'):
			for child in [node.left, node.right]:
				if isinstance(child, Literal) and child.type == 'STR':
					child.type = 'FIELD'

		curr_prec = PRECEDENCE.get(node.op, 0)
		l = to_sql(node.left, curr_prec)
		r = to_sql(node.right, curr_prec)

		if node.op == '><':
			def flatten_concat(n):
				if isinstance(n, BinOp) and n.op == '><':
					return flatten_concat(n.left) + flatten_concat(n.right)
				return [to_sql(n)]

			operands = flatten_concat(node)
			casted_operands = [f"CAST({op} AS STRING)" for op in operands]
			return f"CONCAT({', '.join(casted_operands)})"

		elif node.op == '/=': res = f"{l} != {r}"
		elif node.op == 'rem': res = f"MOD({l}, {r})"
		else: res = f"{l} {node.op} {r}"

		return f"({res})" if parent_prec > curr_prec else res

	if isinstance(node, IfThenElse):
		parts = ["CASE"]
		for cond, res in node.branches:
			parts.append(f"WHEN {to_sql(cond)} THEN {to_sql(res)}")
		if node.else_part:
			parts.append(f"ELSE {to_sql(node.else_part)}")
		parts.append("END")
		return " ".join(parts)

	if isinstance(node, UnaryOp):
		curr_prec = PRECEDENCE.get(f"unary_{node.op}", 6)
		expr_sql = to_sql(node.expr, curr_prec)
		op = "NOT" if node.op == 'not' else node.op
		res = f"{op} {expr_sql}"
		return f"({res})" if parent_prec > curr_prec else res

	if isinstance(node, ArrayLiteral):
		# BigQuery syntax: [item1, item2, item3]
		elements_sql = [to_sql(el) for el in node.elements]
		return f"[{', '.join(elements_sql)}]"

	if isinstance(node, FunctionCall):
		args_sql = [to_sql(arg) for arg in node.args]
		fname = node.name.lower()
		num_args = len(args_sql)	

		# MATH
		if fname == 'max': 		return f"GREATEST({args_sql[0]}, {args_sql[1]})" 
		elif fname == 'min': 	return f"LEAST({args_sql[0]}, {args_sql[1]})"	
		elif fname == 'sum': 	return f"({ ' + '.join(args_sql) })"
		
		# LOGIC
		elif fname == 'member':
			if len(args_sql) < 2: return f"member({args_sql[0]})" 
			item = args_sql[0]
			if isinstance(node.args[1], ArrayLiteral):
				inner = ", ".join(to_sql(el) for el in node.args[1].elements)
				return f"{item} IN ({inner})"
			else:
				return f"{item} IN UNNEST({args_sql[1]})"

		# STRING FUNCTIONS
		elif fname == 'issubstring': 	return f"INSTR({args_sql[2]}, {args_sql[0]}, {args_sql[1]})"
		elif fname == 'ismidstring': 	return f"STRPOS({args_sql[1]}, {args_sql[0]}) > 0"
		elif fname == 'isstartstring': 	return f"STARTS_WITH({args_sql[1]}, {args_sql[0]})"
		elif fname == 'isendstring': 	return f"ENDS_WITH({args_sql[1]}, {args_sql[0]})"
		elif fname == 'length': 		return f"LENGTH({args_sql[0]})"
		elif fname == 'lowertoupper': 	return f"UPPER({args_sql[0]})"
		elif fname == 'uppertolower': 	return f"LOWER({args_sql[0]})"
		elif fname == 'trim': 			return f"TRIM({args_sql[0]})"
		elif fname == 'replace': 		return f"REPLACE({args_sql[2]}, {args_sql[0]}, {args_sql[1]})"

		# CASTING
		elif fname in ('to_integer', 'to_number'): 	return f"CAST({args_sql[0]} AS INT64)"
		elif fname == 'to_real':				   	return f"CAST({args_sql[0]} AS FLOAT64)"
		elif fname == 'to_string':				 	return f"CAST({args_sql[0]} AS STRING)"
		elif fname == 'to_date':				   	return f"CAST({args_sql[0]} AS DATE)"
		elif fname == 'to_datetime':			   	return f"CAST({args_sql[0]} AS DATETIME)"
		elif fname == 'to_timestamp':			  	return f"CAST({args_sql[0]} AS TIMESTAMP)"
		elif fname == 'to_time': 					return f"CAST({args_sql[0]} AS TIME)"

		elif fname.startswith('is_'):
			target_type = fname.split('_')[1].upper()
			target_type = "INT64" if target_type == "INTEGER" else target_type
			return f"SAFE_CAST({args_sql[0]} AS {target_type}) IS NOT NULL"

		# DATE TIME
		elif fname == 'datetime_year':			return f"EXTRACT(YEAR FROM {args_sql[0]})"
		elif fname == 'datetime_month':   		return f"EXTRACT(MONTH FROM {args_sql[0]})"
		elif fname == 'datetime_day':	 		return f"EXTRACT(DAY FROM {args_sql[0]})"
		elif fname == 'datetime_weekday': 		return f"EXTRACT(DAYOFWEEK FROM {args_sql[0]})"
		elif fname == 'date_days_difference':	return f"DATE_DIFF({args_sql[1]}, {args_sql[0]}, DAY)"
		elif fname == 'date_months_difference': return f"DATE_DIFF({args_sql[1]}, {args_sql[0]}, MONTH)"
		elif fname == 'datetime_now': 			return "CURRENT_DATETIME()"
		elif fname == 'datetime_date':
			if len(args_sql) == 3: 		return f"DATE({args_sql[0]}, {args_sql[1]}, {args_sql[2]})" # DATE(2026,01,03)
			elif len(args_sql) == 1: 	return f"DATE({args_sql[0]})"								# DATE(field)

		# SPECIAL CHECKS
		elif fname == '@blank': return f"{args_sql[0]} IS NULL OR {args_sql[0]} = ''"
		elif fname == '@null': return f"{args_sql[0]} IS NULL"

		# WINDOWS 
		elif fname == '@sum': 	return f"SUM({args_sql[0]}) OVER()"
		elif fname == '@min': 	return f"MIN({args_sql[0]}) OVER()"
		elif fname == '@max':	return f"MAX({args_sql[0]}) OVER()"
		elif fname == '@index':	return "ROW_NUMBER() OVER()"
		elif fname == '@offset': # 0: field_name, 1: offset_value
			field = args_sql[0]
			offset_value = args_sql[1] if num_args >= 2 else "1"
			func = "LAG" if int(offset_value) >= 0 else "LEAD"
			return f'{func}({field},{abs(int(offset_value))}) OVER()'

		# Default fallback
		return f"{node.name}({', '.join(args_sql)})"

	return ""
