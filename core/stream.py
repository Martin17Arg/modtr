import collections
from core import sql_nodes

def node_factory(ns, all_nodes_dict):
	mapping = {
	"Aggregate":	sql_nodes.AggregateNode,
	"Database": 	sql_nodes.DatabaseNode,
	"ImportFile": 	sql_nodes.ImportFileNode,
	"Append": 		sql_nodes.AppendNode,
	"Distinct": 	sql_nodes.DistinctNode,
	"Merge": 		sql_nodes.MergeNode,
	"Select": 		sql_nodes.SelectNode,
	"Derive": 		sql_nodes.DeriveNode,
	"Filler": 		sql_nodes.FillerNode,
	"Filter": 		sql_nodes.FilterNode,
	"SuperNode": 	sql_nodes.SuperNode,
 	}

	cls = mapping.get(ns.get("node_type"), sql_nodes.SQLNode)
	
	return cls(ns, all_nodes_dict)


class Stream:
	def __init__(self, nodes_data_dict, manual_priority_ids=None):
		"""
		:param nodes_data_dict: The dictionary of node JSONs.
		:param manual_priority_ids: List of IDs to execute first in a specific order.
		"""
		self.raw_data = nodes_data_dict
		self.manual_priority_ids = manual_priority_ids or []
		self.nodes = {nid: node_factory(ns, self.raw_data) for nid, ns in nodes_data_dict.items()}

	def get_execution_order(self):
		""" Calculates execution order, starting with manual priorities.  """
		order = []
		# 1. Add manual priorities first (e.g., procedures)
		for nid in self.manual_priority_ids:
			if nid in self.nodes:
				order.append(nid)

		# 2. Build in-degree map for the remaining nodes
		# Predecessors are retrieved from the node instance
		in_degree = {nid: len(node.predecessors) for nid, node in self.nodes.items() if nid not in order}
		
		# 3. Standard Topological Sort for the rest
		# Initial nodes have zero predecessors
		queue = collections.deque([
			nid for nid, deg in in_degree.items() 
			if deg == 0 or all(pred in order for pred in self.nodes[nid].predecessors)
		])

		while queue:
			u = queue.popleft()
			if u not in order:
				order.append(u)
			
			# Find nodes that list 'u' as a predecessor
			for nid, node in self.nodes.items():
				if u in node.predecessors and nid not in order:
					in_degree[nid] -= 1
					if in_degree[nid] == 0:
						queue.append(nid)
		
		return order

# Add this to stream.py
	def to_sql(self):
		order = self.get_execution_order()
		cte_definitions = []
	
		for nid in order:
			node = self.nodes[nid]
		
			#if node.type == "Database" and getattr(node, 'procedure', False):
			#	continue 

			sql_body = node.to_sql()
			if sql_body:
				cte_definitions.append(f"{node.nombre_cte} AS (\n{sql_body}\n)")

		# Join all CTEs with commas
		full_sql = "WITH " + ",\n".join(cte_definitions)
	
		# The final SELECT comes from the very last node in the ordered list
		final_node_cte = self.nodes[order[-1]].nombre_cte
		full_sql += f"\nSELECT * FROM {final_node_cte};"
	
		return full_sql
