import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RUTAS_DIR = os.path.join(BASE_DIR, 'rutas')

def get_stream_paths(folder_name):
	stream_path = os.path.join(RUTAS_DIR, folder_name)
	
	return {
		"base": stream_path,
		"raw": os.path.join(stream_path, 'raw_data.txt'),
		"clean": os.path.join(stream_path, 'clean_nodos.json')
	}
