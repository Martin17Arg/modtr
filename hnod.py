#!/usr/bin/python3
import json
import argparse
import sys
from const import NODOS_CLEAN
from core.node_logic import (
	identificar_nodos, 
    nodo_conectado, 
    obtener_arbol_dependencias, 
    lista_campos
	)

def info_nodos(nodos,lista_nodos):
	print(f'{"Id_Nodo":<20}{"Tipo":<20}{"Etiqueta":<20}'.encode('latin-1').decode('utf-8'))
	for n in lista_nodos:
		print(f'{nodos[n]["node_id"]:<20}{nodos[n]["node_type"]:<20}{nodos[n]["node_label"]:<20}'.encode('latin-1').decode('utf-8'))

# CLI
if __name__ == "__main__":

	parser = argparse.ArgumentParser(
		prog='hnod.py',
		description='Utils para extraer info de nodos.json'
	)

	parser.add_argument('-v','--verbose',action='store_true',help='Verbose mode')
	parser.add_argument('-t', '--terminales', action='store_true', help='Listar todos los nodos terminales')
	parser.add_argument('-p','--predecesores',metavar='ID_NODO', help='Predecesores del nodo')
	parser.add_argument('-s','--sucesores',metavar='ID_NODO', help='Sucesores del nodo')
	parser.add_argument('-d','--dep',metavar='ID_NODO', help='Arbol de nodos')
	parser.add_argument('-c','--campos',nargs='?',const='TODOS',metavar='ID_NODO', help='Lista de campos utilizados por el nodo o la ruta')
	parser.add_argument('-n','--nodos_info',nargs='?',const='TODOS',metavar='ID_NODO', help='Lista de nodos')
	
	args = parser.parse_args()
	
	with open(NODOS_CLEAN, 'r') as f:
		nodos = json.load(f)

	if args.terminales:
		terminales = identificar_nodos(nodos,"terminales")
		if args.verbose: info_nodos(nodos, terminales)
		else:
			for n in terminales: print(n)

	if args.predecesores is not None:
		preds = nodo_conectado(nodos,args.predecesores)
		if args.verbose: print(f"Predecesores de {args.predecesores}: {preds}")
		else:
			for n in preds: print(n)

	if args.sucesores is not None:
		sucs = nodo_conectado(nodos,args.sucesores,"succesors")
		if args.verbose: print(f"Sucesores de {args.sucesores}: {sucs}")
		else:
			for n in sucs: print(n)

	if args.dep is not None:
		if args.dep in nodos:
			arbol = obtener_arbol_dependencias(nodos,args.dep)
			print(json.dumps(arbol,indent=4))	
		else:
			print(f"Error: El nodo {args.dep} no existe.")

	if args.campos is not None and args.campos:
		target_nodo = None if args.campos == 'TODOS' else args.campos 
		print(lista_campos(nodos,target_nodo))

	if args.nodos_info:
		ns = identificar_nodos(nodos)
		if args.verbose: info_nodos(nodos,ns)
		else:
			for n in ns: print(n)
