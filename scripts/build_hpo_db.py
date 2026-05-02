import sqlite3
import json
import csv
import os
import time

def parse_hp_json(json_path):
    """Đọc dữ liệu từ hp.json và trả về map: HPO_ID -> {name, definition, synonyms}"""
    print(f"Reading file {json_path}...")
    start_time = time.time()
    hpo_terms = {}
    
    with open(json_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    nodes = data.get('graphs', [{}])[0].get('nodes', [])
    for node in nodes:
        node_id = node.get('id', '')
        node_id_parts = node_id.split('/')[-1]
        if not node_id_parts.startswith("HP_"):
            continue
        
        hpo_id = node_id_parts.replace("_", ":")
        name = node.get('lbl', '')
        
        # Lấy định nghĩa y khoa an toàn
        meta = node.get('meta') or {}
        definition_dict = meta.get('definition') or {}
        definition = definition_dict.get('val', '') if isinstance(definition_dict, dict) else ''
        
        # Lấy danh sách từ đồng nghĩa an toàn
        synonyms_list = []
        synonyms_raw = meta.get('synonyms') or []
        for syn in synonyms_raw:
            if isinstance(syn, dict):
                syn_val = syn.get('val', '')
                if syn_val:
                    synonyms_list.append(syn_val)
            
        hpo_terms[hpo_id] = {
            'name': name,
            'definition': definition,
            'synonyms': json.dumps(synonyms_list, ensure_ascii=False)  # Lưu dạng JSON string
        }
        
    end_time = time.time()
    print(f"Loaded {len(hpo_terms)} HPO terms in {end_time - start_time:.2f} seconds.")
    return hpo_terms

def get_frequency_value(raw_freq):
    """Quy đổi tần suất lâm sàng dạng chữ/phân số sang số thực từ 0.0 -> 1.0"""
    freq_map = {
        'HP:0040280': 1.0,   # Obligate (100%)
        'HP:0040281': 0.9,   # Very frequent (80-99%)
        'HP:0040282': 0.55,  # Frequent (30-79%)
        'HP:0040283': 0.17,  # Occasional (5-29%)
        'HP:0040284': 0.025, # Very rare (1-4%)
        'HP:0040285': 0.0    # Excluded (0%)
    }
    if not raw_freq:
        return 0.1  # Tần suất mặc định nếu không khai báo
        
    if '/' in raw_freq:
        try:
            num, denom = raw_freq.split('/')
            return float(num) / float(denom)
        except Exception:
            return 0.1
            
    return freq_map.get(raw_freq, 0.1)

def build_sqlite_database(json_path, hpoa_path, db_path):
    overall_start = time.time()
    
    # 1. Parse thông tin triệu chứng từ hp.json
    hpo_terms = parse_hp_json(json_path)
    
    # 2. Kết nối SQLite và tạo bảng
    print(f"Connecting to SQLite database at: {db_path}...")
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    cursor.execute("DROP TABLE IF EXISTS hpo_disease_annotations;")
    cursor.execute("""
        CREATE TABLE hpo_disease_annotations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            hpo_id TEXT NOT NULL,
            hpo_name TEXT,
            disease_id TEXT NOT NULL,
            disease_name TEXT,
            definition TEXT,
            synonyms TEXT,
            frequency TEXT,
            frequency_value REAL
        );
    """)
    
    # 3. Đọc dữ liệu từ phenotype.hpoa và chuẩn bị ghi dữ liệu theo lô (Batch Insert)
    print(f"Reading file {hpoa_path}...")
    insert_data = []
    skipped_count = 0
    
    with open(hpoa_path, 'r', encoding='utf-8') as f:
        # Lọc các dòng chú thích bắt đầu bằng '#'
        lines = [line for line in f if not line.startswith('#')]
        reader = csv.DictReader(lines, delimiter='\t')
        
        for row in reader:
            # Lọc khắt khe theo yêu cầu thiết kế: aspect phải là 'P' và qualifier không được là 'NOT'
            aspect = row.get('aspect', '')
            qualifier = row.get('qualifier', '')
            
            if aspect != 'P' or qualifier == 'NOT':
                skipped_count += 1
                continue
                
            hpo_id = row.get('hpo_id', '')
            disease_id = row.get('database_id', '')
            disease_name = row.get('disease_name', '')
            raw_freq = row.get('frequency', '')
            
            # Quy đổi tần suất sang số thực
            freq_value = get_frequency_value(raw_freq)
            
            # Lấy thông tin triệu chứng bổ trợ từ dữ liệu hp.json đã parse
            hpo_info = hpo_terms.get(hpo_id, {'name': '', 'definition': '', 'synonyms': '[]'})
            
            insert_data.append((
                hpo_id,
                hpo_info['name'],
                disease_id,
                disease_name,
                hpo_info['definition'],
                hpo_info['synonyms'],
                raw_freq,
                freq_value
            ))
            
    print(f"Finished reading phenotype.hpoa. Valid rows: {len(insert_data)}, skipped: {skipped_count}.")
    
    # 4. Thực thi chèn dữ liệu siêu tốc bằng executemany và transaction
    print("Inserting data into SQLite...")
    start_insert = time.time()
    cursor.executemany("""
        INSERT INTO hpo_disease_annotations 
        (hpo_id, hpo_name, disease_id, disease_name, definition, synonyms, frequency, frequency_value)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?);
    """, insert_data)
    print(f"Inserted all data in {time.time() - start_insert:.2f} seconds.")
    
    # 5. Tạo chỉ mục (Index) sau khi chèn để tối ưu hóa hiệu năng
    print("Building database indexes...")
    start_index = time.time()
    cursor.execute("CREATE INDEX idx_hpo_id ON hpo_disease_annotations (hpo_id);")
    cursor.execute("CREATE INDEX idx_disease_id ON hpo_disease_annotations (disease_id);")
    cursor.execute("CREATE INDEX idx_hpo_frequency ON hpo_disease_annotations (hpo_id, frequency_value DESC);")
    print(f"Created indexes in {time.time() - start_index:.2f} seconds.")
    
    conn.commit()
    conn.close()
    
    print(f"Success! SQLite database created at: {db_path}")
    print(f"Total execution time: {time.time() - overall_start:.2f} seconds.")

if __name__ == "__main__":
    # Tự động phát hiện thư mục chứa script để cài đặt đường dẫn tuyệt đối
    script_dir = os.path.dirname(os.path.abspath(__file__))
    
    json_file = os.path.join(script_dir, "data", "hp.json")
    hpoa_file = os.path.join(script_dir, "data", "phenotype.hpoa")
    db_file = os.path.join(script_dir, "hpo_annotations.db")
    
    build_sqlite_database(json_file, hpoa_file, db_file)
