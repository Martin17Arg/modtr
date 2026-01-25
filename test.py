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
	)
from core.file_handler import cargar_nodos

# DEBUG
import sys

n = sys.argv[1]
ns = cargar_nodos() 
nsn = ns[n]
tipo_nodo = sys.argv[2]

print(n,tipo_nodo)

if tipo_nodo == "Aggregate":
	nodo = AggregateNode(nsn)

if tipo_nodo == "Database":
	nodo = DatabaseNode(nsn)
	print("Procedure or query: ",nodo.procedure)

if tipo_nodo == "ImportFile":
	nodo = ImportFileNode(nsn)	

if tipo_nodo == "Append":
	nodo = AppendNode(nsn)	

if tipo_nodo == "Distinct":
	nodo = DistinctNode(nsn)	

if tipo_nodo == "Merge":
	nodo = MergeNode(nsn)

if tipo_nodo == "Select":
	nodo = SelectNode(nsn)

if tipo_nodo == "Derive":
	nodo = DeriveNode(nsn)
print(nodo.to_sql())
