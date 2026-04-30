import os
import importlib
from pathlib import Path

# __path__ ở đây chính là thư mục samples/agents
base_path = Path(__path__[0])

for agent_file in base_path.rglob('direct_tools.py'):
    # Lấy phần đường dẫn tính từ thư mục base, chuyển thành module path
    # Ví dụ: .../samples/agents/recipe_agent/agent.py -> recipe_agent.agent
    rel_path = agent_file.relative_to(base_path).with_suffix('')  # bỏ đuôi .py
    module_name = '.'.join(('backend', 'agents',) + tuple(rel_path.parts))
    importlib.import_module(module_name)

for agent_file in base_path.rglob('agent.py'):
    # Lấy phần đường dẫn tính từ thư mục base, chuyển thành module path
    # Ví dụ: .../samples/agents/recipe_agent/agent.py -> recipe_agent.agent
    rel_path = agent_file.relative_to(base_path).with_suffix('')  # bỏ đuôi .py
    module_name = '.'.join(('backend', 'agents',) + tuple(rel_path.parts))
    importlib.import_module(module_name)
    
