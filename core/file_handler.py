import os
import json
import ast

EMPTY_ELEMENTS = (
	None,
	 "", 
	{},
	"None",
)

KEYS_TO_REMOVE = ( "repository_last_modified_date", "x_pos", "y_pos", "cache_enabled", "use_custom_name", "script_language", "paginate_output", "output_format", "lines_per_page", "use_output_name", "default_value_mode", "import_date_time", "use_credential", "split_text", "RowsAffected", "transpose_data", "strip_spaces", "use_quotes", "contiguous", "bin_count", "allow_approximation", "keys_pre_sorted", "single_large-input", "use_existing_sort_keys", "existing_sort_keys", "use_existing_keys", "existing_keys", "geo_type", "has_coordinate_system")

def clean_empty(data):

	if isinstance(data, dict):
		return {
			k: v_clean for k, v in data.items() 
			if k not in KEYS_TO_REMOVE and (v_clean := clean_empty(v)) not in EMPTY_ELEMENTS 
			
		}
	elif isinstance(data, list):
		return [v_clean for v in data if (v_clean := clean_empty(v)) not in EMPTY_ELEMENTS]
	else:
		return data

def cargar_nodos(file_path):
	"""Loads a JSON file from a specific path."""
	with open(file_path, 'r', encoding='utf-8') as f:
		data = json.load(f)
	return data

def clean_raw_data(raw_txt_path, output_json_path):
	""" Parses the Modeler raw text file, cleans the data, and saves it to a JSON file.  """
	with open(raw_txt_path, 'r', encoding='latin-1') as f: raw_content = f.read()
	data = ast.literal_eval(raw_content)
	clean_nodos = clean_empty(data)
	with open(output_json_path, 'w', encoding='utf-8') as f: json.dump(clean_nodos, f, indent=4)
		
