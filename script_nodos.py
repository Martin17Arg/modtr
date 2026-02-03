import modeler.api
stream = modeler.script.stream()

catalogo_nodos = dict()
PROPIEDADES_PROHIBIDAS = ["epassword", "password", "userpassword"]

def procesar_nodos_recursivo(diagrama, parent_id="None"):
	global catalogo_nodos
	
	for n in diagrama.iterator():
		id_ = str(n.getID())
		tipo_str = str(n.getTypeName())
		
		# 1. Using direct Boolean methods from the Node object
		is_init = n.isInitial()	# True if Source-type node
		is_term = n.isTerminal()   # True if Export/Graph/Terminal-type node

		# 2. Get Predecessors via the diagram context
		preds_objects = diagrama.predecessors(n)
		predecessors_ids = []
		if preds_objects is not None:
			for p_node in preds_objects:
				predecessors_ids.append(str(p_node.getID()))

		# 3. Create the flat entry
		catalogo_nodos[id_] = {
			"node_id": id_,
			"parent_id": parent_id,
			"is_initial": is_init,
			"is_terminal": is_term,
			"predecessors": predecessors_ids,
			"node_type": tipo_str,
			"node_label": str(n.getLabel()),
			"x_pos": n.getXPosition(),
			"y_pos": n.getYPosition(),
			"properties": {}
		}
		
		# 4. Capture properties (with safe retrieval)
		for p in n.propertyIterator():
			if str(p).lower() in PROPIEDADES_PROHIBIDAS:
				continue
			try:
				if n.isKeyedProperty(p):
					ks = n.getKeyedPropertyKeys(p)
					if ks is not None:
						p_dict = dict()
						for k in ks:
							p_dict[k] = str(n.getKeyedPropertyValue(p, k))
						catalogo_nodos[id_]["properties"][p] = p_dict
				else:
					val = n.getPropertyValue(p)
					catalogo_nodos[id_]["properties"][p] = str(val)
			except:
				continue 

		# 6. Capture Output Data Model (Columns)
		catalogo_nodos[id_]["columns"] = {}
		try:
			# Get the output data model from the node
			data_model = n.getOutputDataModel()
			if data_model is not None:
				for field in data_model:
					f_name = field.getColumnName()
					catalogo_nodos[id_]["columns"][f_name] = {
						"storage": str(field.getStorage()),
						"measure": str(field.getMeasure())
					}
		except: pass

		# 5. Recursion for Supernodes
		if tipo_str.endswith("_super"):
			child_diagram = n.getChildDiagram()
			if child_diagram is not None:
				procesar_nodos_recursivo(child_diagram, parent_id=id_)

# Execute recursion
procesar_nodos_recursivo(stream)

print(catalogo_nodos)
