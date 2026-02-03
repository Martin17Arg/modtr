import sys
import os
from const import get_stream_paths
from core.file_handler import clean_raw_data, cargar_nodos
from core.stream import Stream

def main():
	if len(sys.argv) < 2:
		print("[ERROR] Usage: python main.py <stream_folder_name>",file=sys.stderr)
		sys.exit(1)

	# Carpeta correspondiente a la ruta
	folder_name = sys.argv[1]
	paths = get_stream_paths(folder_name)

	if not os.path.exists(paths["base"]):
		print(f"[ERROR] 'rutas/{folder_name}' not found.",file=sys.stderr)
		sys.exit(1)

	# 1. Convertir raw_data.txt -> clean_nodos.json
	clean_raw_data(paths["raw"], paths["clean"])

	# 2. Load nodes and generate SQL
	nodes_data = cargar_nodos(paths["clean"])
	modeler_stream = Stream(nodes_data)
	
	sql_output = modeler_stream.to_sql()
	
	# 3. Exportar SQL
	output_sql_path = os.path.join(paths["base"], f"{folder_name}.sql")
	with open(output_sql_path, "w") as f:
		f.write(sql_output)

if __name__ == "__main__":
	main()
