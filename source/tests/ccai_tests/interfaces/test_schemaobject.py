"""
    .. module:: test_schemaobject
        :platform: Darwin, Linux, Unix, Windows
        :synopsis: Unit tests covering field inheritance in
                   :class:`ccai.interfaces.schemaobject.SchemaObject`.

    .. moduleauthor:: Code Craft AI
"""

import unittest

from ccai.interfaces.schemafield import Field
from ccai.interfaces.schemaobject import SchemaObject


class _BaseSchema(SchemaObject):
    x = Field(int)


class _ChildSchema(_BaseSchema):
    y = Field(int)


class _DefaultBaseSchema(SchemaObject):
    level = Field(str, default="info")


class _DefaultChildSchema(_DefaultBaseSchema):
    name = Field(str)


class _OverridingChildSchema(_DefaultBaseSchema):
    level = Field(str, default="debug")


class TestSchemaObjectInheritedFields(unittest.TestCase):
    """
        Verifies a derived schema keeps the fields declared on its bases (MYT-719).
    """

    def test_child_fields_include_base_fields(self) -> None:
        """
            Verifies the field registry of a derived schema includes the base fields.

            :returns: ``None``
        """
        self.assertEqual(sorted(_ChildSchema._fields.keys()), ["x", "y"])
        return

    def test_base_fields_unchanged_by_child(self) -> None:
        """
            Verifies declaring a derived schema does not add its fields to the base.

            :returns: ``None``
        """
        self.assertEqual(sorted(_BaseSchema._fields.keys()), ["x"])
        return

    def test_child_to_dict_includes_base_field(self) -> None:
        """
            Verifies :meth:`to_dict` serialises the inherited field.

            :returns: ``None``
        """
        self.assertEqual(_ChildSchema(x=1, y=2).to_dict(), {"x": 1, "y": 2})
        return

    def test_child_equality_considers_base_field(self) -> None:
        """
            Verifies equality compares the inherited field.

            :returns: ``None``
        """
        self.assertNotEqual(_ChildSchema(x=1, y=2), _ChildSchema(x=99, y=2))
        return

    def test_child_applies_base_field_default(self) -> None:
        """
            Verifies the default of an inherited field is applied.

            :returns: ``None``
        """
        self.assertEqual(_DefaultChildSchema(name="n").level, "info")
        return

    def test_child_field_overrides_base_field(self) -> None:
        """
            Verifies a field redeclared in the derived class body overrides the base one.

            :returns: ``None``
        """
        self.assertEqual(_OverridingChildSchema().level, "debug")
        return


if __name__ == "__main__":
    unittest.main()
