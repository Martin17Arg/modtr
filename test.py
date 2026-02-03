#!/usr/bin/python3

import json
from core.sql_nodes import (
	AggregateNode, 
	DatabaseNode, 
	ImportFileNode,
	AppendNode,
	DistinctNode,
	MergeNode,
	SelectNode,
	DeriveNode,
	FillerNode,
	FilterNode,
	)
from core.file_handler import cargar_nodos

# DEBUG
import sys

n = sys.argv[1]
ns = cargar_nodos() 
nsn = ns[n]
tipo_nodo = sys.argv[2]

print(n,tipo_nodo)

if tipo_nodo 	== "Aggregate": 	nodo = AggregateNode(nsn)
elif tipo_nodo 	== "Database": 		nodo = DatabaseNode(nsn)
elif tipo_nodo 	== "ImportFile": 	nodo = ImportFileNode(nsn)	
elif tipo_nodo 	== "Append": 		nodo = AppendNode(nsn)	
elif tipo_nodo 	== "Distinct": 		nodo = DistinctNode(nsn)	
elif tipo_nodo 	== "Merge": 		nodo = MergeNode(nsn)
elif tipo_nodo 	== "Select": 		nodo = SelectNode(nsn)
elif tipo_nodo 	== "Derive": 		nodo = DeriveNode(nsn)
elif tipo_nodo 	== "Filler": 		nodo = FillerNode(nsn)
elif tipo_nodo 	== "Filter": 		nodo = FilterNode(nsn)

if tipo_nodo: print(nodo.to_sql())
