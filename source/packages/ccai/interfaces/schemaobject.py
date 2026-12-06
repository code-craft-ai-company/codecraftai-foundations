"""
    .. module:: schemaobject
    :platform: Darwin, Linux, Unix, Windows
    :synopsis: Base class for all generated schema types with Field descriptor support.
    
    .. moduleauthor:: Myron Walker <myron.walker@gmail.com>
"""

from typing import Any, Dict, Type, TypeVar

from ccai.interfaces.schemafield import Field


T = TypeVar('T', bound='SchemaObject')


class SchemaObjectMeta(type):
    """
        Metaclass for SchemaObject that collects Field descriptors.
    """
    
    def __new__(mcs, name, bases, namespace, **kwargs):
        # Collect all Field descriptors, starting with the ones inherited from the
        # bases (leftmost base wins, as in the MRO) so a derived schema keeps its
        # base fields; the class body's own Field entries override inherited ones.
        fields: Dict[str, Field] = {}

        for base in reversed(bases):
            base_fields = getattr(base, "_fields", None)
            if isinstance(base_fields, dict):
                fields.update(base_fields)

        for key, value in namespace.items():
            if isinstance(value, Field):
                fields[key] = value
        
        # Store field registry on the class
        namespace['_fields'] = fields
        
        # Create the class
        cls = super().__new__(mcs, name, bases, namespace, **kwargs)
        
        return cls


class SchemaObject(metaclass=SchemaObjectMeta):
    """
        Base class for all generated schema types.
        
        Uses Field descriptors for declarative field definition.
        Provides serialization/deserialization support via to_dict and from_dict methods.
    """
    
    # Class-level registry (populated by metaclass)
    _fields: Dict[str, Field] = {}
    
    def __init__(self, **kwargs):
        """
            Initialize the schema object with provided keyword arguments.
            
            :param kwargs: Field values to set on the object
        """
        # Set all fields from kwargs
        for field_name, field_descriptor in self._fields.items():
            if field_name in kwargs:
                setattr(self, field_name, kwargs[field_name])
            elif field_descriptor.default is not None:
                setattr(self, field_name, field_descriptor.default)
            elif not field_descriptor.required:
                setattr(self, field_name, None)
            # Required fields without values will raise AttributeError when accessed
        
        # Allow extra fields for flexibility
        for key, value in kwargs.items():
            if key not in self._fields:
                setattr(self, key, value)
        return
    
    def to_dict(self) -> Dict[str, Any]:
        """
            Convert the object to a dictionary suitable for JSON serialization.

            A field declared with ``wire_name`` is emitted under that key; every other field is
            emitted under its Python attribute name.
            
            :returns: Dictionary representation of the object
        """
        result: Dict[str, Any] = {}
        
        for field_name, field_descriptor in self._fields.items():
            value = getattr(self, field_name, None)

            result_key = field_name
            if getattr(field_descriptor, "wire_name", None) is not None:
                result_key = field_descriptor.wire_name
            
            if value is None:
                # Skip None values unless field is required
                if field_descriptor.required:
                    result[result_key] = None
                continue
            
            # Handle nested SchemaObjects
            if isinstance(value, SchemaObject):
                result[result_key] = value.to_dict()
            # Handle lists of SchemaObjects
            elif isinstance(value, list):
                result[result_key] = [
                    item.to_dict() if isinstance(item, SchemaObject) else item
                    for item in value
                ]
            # Handle dicts with SchemaObject values
            elif isinstance(value, dict):
                result[result_key] = {
                    k: v.to_dict() if isinstance(v, SchemaObject) else v
                    for k, v in value.items()
                }
            else:
                result[result_key] = value
        
        return result
    
    @classmethod
    def from_dict(cls: Type[T], data: Dict[str, Any]) -> T:
        """
            Create an instance from a dictionary.

            A field declared with ``wire_name`` is read from that key, falling back to its Python
            attribute name when the key is absent, so dictionaries keyed by attribute name still
            load.  When both keys are present the ``wire_name`` key wins.  Keys that match no field
            are passed to the constructor unchanged, as before.
            
            :param data: Dictionary with field values
            
            :returns: New instance of the schema object
        """
        if not isinstance(data, dict):
            # If data is not a dict, return as-is (might be primitive type)
            return data  # type: ignore

        init_kwargs: Dict[str, Any] = dict(data)

        for field_name, field_descriptor in cls._fields.items():
            wire_name = getattr(field_descriptor, "wire_name", None)
            if wire_name is not None and wire_name != field_name and wire_name in init_kwargs:
                init_kwargs[field_name] = init_kwargs.pop(wire_name)
        
        # Create instance with the data
        instance = cls(**init_kwargs)
        
        return instance
    
    def __repr__(self) -> str:
        """
            String representation of the object.
        """
        field_strs = []
        for field_name in self._fields.keys():
            value = getattr(self, field_name, None)
            if value is not None:
                field_strs.append(f"{field_name}={value!r}")
        
        return f"{self.__class__.__name__}({', '.join(field_strs)})"
    
    def __eq__(self, other: Any) -> bool:
        """
            Equality comparison based on field values.
        """
        if not isinstance(other, self.__class__):
            return False
        
        for field_name in self._fields.keys():
            if getattr(self, field_name, None) != getattr(other, field_name, None):
                return False
        
        return True
