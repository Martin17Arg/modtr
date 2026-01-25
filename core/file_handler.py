import json
import ast
from const import NODOS_CLEAN,NODOS_RAW,RAW_TXT
import json


EMPTY_ELEMENTS = (
	None,
	 "", 
	{},
	"None",
)

KEYS_TO_REMOVE = (
	"repository_last_modified_date",
	"x_pos",
	"y_pos",
	"cache_enabled",
	"use_custom_name",
	"script_language",
	"paginate_output",
	"output_format",
	"lines_per_page",
	"use_output_name",
	"default_value_mode",
	"import_date_time",
	"use_credential",
	"split_text",
	"RowsAffected",
	"transpose_data",
	"strip_spaces",
	"use_quotes",
	"contiguous",
	"bin_count",
	"allow_approximation",
	"keys_pre_sorted",
	"single_large-input",
	"use_existing_sort_keys",
	"existing_sort_keys",
	"use_existing_keys",
	"existing_keys",
	"geo_type",
	"has_coordinate_system",
)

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

def cargar_nodos():
	with open(NODOS_CLEAN,'r') as f: data = json.load(f)
	return data

# Leer txt con ouput de Modeler
with open(RAW_TXT, 'r') as f: raw_data = f.read().encode('latin-1').decode('utf-8')
data = ast.literal_eval(raw_data)

# Escribir nodos con todas los campos
with open(NODOS_RAW,'w') as f: json.dump(data,f,indent=4)

# Escribir con campos limpios
clean_nodos = clean_empty(data)
with open(NODOS_CLEAN,'w') as f: json.dump(clean_nodos,f,indent=4)

