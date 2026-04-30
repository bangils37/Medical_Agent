import importlib
from pathlib import Path

from backend.utils.logging import get_logger

logger = get_logger(__name__)

# __path__[0] ở đây chính là thư mục graph/
base_path = Path(__path__[0])

# Thư mục nodes/ bên trong graph/
nodes_path = base_path / "nodes"

# Duyệt tất cả file .py trong nodes/ (bỏ qua __init__.py)
for py_file in nodes_path.rglob("*.py"):
    if py_file.name == "__init__.py":
        continue

    # Lấy đường dẫn tính từ thư mục 'graph'
    # ví dụ: .../agents/event_manager_agent/graph/nodes/tool_analysis_node.py
    # -> nodes.tool_analysis_node
    rel_path = py_file.relative_to(base_path).with_suffix('')

    # Ghép lại thành module path đầy đủ: backend.agents.medical_agent.graph.nodes.xxx
    module_name = '.'.join(('backend', 'agents', 'medical_agent', 'graph') + tuple(rel_path.parts))

    try:
        importlib.import_module(module_name)
        #print(f"Successfully imported module: {module_name}")
        logger.debug(f"Successfully imported module: {module_name}")
    except Exception as e:
        #print(f"Failed to import module {module_name}: {e}")
        logger.error(f"Failed to import module {module_name}: {e}", exc_info=True)
