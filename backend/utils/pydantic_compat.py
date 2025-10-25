try:
    from pydantic.v1 import BaseModel, Field
except ImportError:
    from pydantic import BaseModel, Field

# Tạm thời dùng cách này để fix lỗi conflict giữa LangChain (v1) và FastAPI (v2)