from __future__ import annotations
from typing import Optional, Union, List, Any
from pydantic import BaseModel, ConfigDict, Field

class _ClassDictBase(BaseModel):
    """
    Lightweight base that behaves like a dict-friendly DTO.
    """
    model_config = ConfigDict(extra="allow", populate_by_name=True, arbitrary_types_allowed=True)

    def to_dict(self, exclude_none: bool = False) -> dict:
        return self.model_dump(exclude_none=exclude_none, by_alias=True)

    @classmethod
    def from_dict(cls, data: Any):
        if isinstance(data, cls):
            return cls.model_validate(data.model_dump())
        return cls.model_validate(data)

class UserDTO(_ClassDictBase):
    id: Optional[int] = None
    login: Optional[str] = None

class AppUserDTO(_ClassDictBase):
    id: Optional[int] = None
    fullName: Optional[str] = None
    phoneNumber: Optional[str] = None
    dob: Optional[str] = None
    address: Optional[str] = None
    description: Optional[str] = None
    apiKey: Optional[str] = None
    user: Optional[UserDTO] = None

    def get(self, key, default=None):
        return getattr(self, key, default)

class MedicalWorkflowDTO(_ClassDictBase):
    id: Optional[int] = None
    name: Optional[str] = None
    owner: Optional[AppUserDTO] = None

class MedicalMemberDTO(_ClassDictBase):
    id: Optional[int] = None
    relation: Optional[str] = None
    medical: Optional[MedicalWorkflowDTO] = None
    member: Optional[AppUserDTO] = None

class BaseEventDTO(_ClassDictBase):
    id: Optional[int] = None
    title: Optional[str] = None
    repeatType: Optional[str] = None
    description: Optional[str] = None
    eventTime: Optional[str] = None
    createdDate: Optional[str] = None
    category: Optional[str] = None

class EventDTO(BaseEventDTO):
    startDate: Optional[str] = None
    cronExpression: Optional[str] = None
    cronExclude: Optional[Union[str, List[str]]] = None
    status: Optional[int] = None
    jobId: Optional[Union[int, str]] = None
    appUser: Optional[AppUserDTO] = None
    medical: Optional[MedicalWorkflowDTO] = None

