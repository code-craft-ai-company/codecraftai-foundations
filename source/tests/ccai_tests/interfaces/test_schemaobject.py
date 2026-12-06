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


class _BranchSchema(SchemaObject):
    name = Field(str, required=True)
    links = Field(dict, required=True, wire_name="_links")
    odata_type = Field(str, wire_name="@odata.type")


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


class TestFieldWireName(unittest.TestCase):
    """
        Verifies ``Field(wire_name=...)`` and its use by :meth:`SchemaObject.to_dict` and
        :meth:`SchemaObject.from_dict` (MYT-787).
    """

    def test_wire_name_defaults_to_none(self) -> None:
        """
            Verifies a field declared without ``wire_name`` has ``None``.

            :returns: ``None``
        """
        self.assertIsNone(Field(int).wire_name)
        return

    def test_wire_name_is_stored(self) -> None:
        """
            Verifies the descriptor keeps the declared wire name next to the Python name.

            :returns: ``None``
        """
        descriptor = _BranchSchema._fields["links"]
        self.assertEqual(descriptor.wire_name, "_links")
        self.assertEqual(descriptor.name, "links")
        return

    def test_wire_name_must_be_str(self) -> None:
        """
            Verifies a non-string ``wire_name`` raises ``TypeError``.

            :returns: ``None``
        """
        with self.assertRaises(TypeError):
            Field(int, wire_name=5)  # type: ignore[arg-type]
        return

    def test_wire_name_must_not_be_empty(self) -> None:
        """
            Verifies an empty ``wire_name`` raises ``ValueError``.

            :returns: ``None``
        """
        with self.assertRaises(ValueError):
            Field(int, wire_name="")
        return

    def test_from_dict_reads_wire_name(self) -> None:
        """
            Verifies :meth:`from_dict` maps the wire key onto the Python attribute.

            :returns: ``None``
        """
        branch = _BranchSchema.from_dict({"name": "main", "_links": {"html": "h", "self": "s"}})
        self.assertEqual(branch.links, {"html": "h", "self": "s"})
        return

    def test_from_dict_does_not_leave_wire_key_attribute(self) -> None:
        """
            Verifies the wire key is consumed rather than also set as an extra attribute.

            :returns: ``None``
        """
        branch = _BranchSchema.from_dict({"name": "main", "_links": {}})
        self.assertNotIn("_links", vars(branch))
        return

    def test_from_dict_reads_non_identifier_wire_name(self) -> None:
        """
            Verifies a wire key that is not a Python identifier is mapped.

            :returns: ``None``
        """
        branch = _BranchSchema.from_dict({"name": "main", "_links": {}, "@odata.type": "#x"})
        self.assertEqual(branch.odata_type, "#x")
        return

    def test_from_dict_falls_back_to_python_name(self) -> None:
        """
            Verifies a dictionary keyed by the Python name still loads.

            :returns: ``None``
        """
        branch = _BranchSchema.from_dict({"name": "main", "links": {"a": 1}})
        self.assertEqual(branch.links, {"a": 1})
        return

    def test_from_dict_wire_name_wins_over_python_name(self) -> None:
        """
            Verifies the wire key wins when both keys are present.

            :returns: ``None``
        """
        branch = _BranchSchema.from_dict({"name": "main", "links": {"py": 1}, "_links": {"wire": 2}})
        self.assertEqual(branch.links, {"wire": 2})
        return

    def test_from_dict_does_not_change_input(self) -> None:
        """
            Verifies the dictionary given is left as it was.

            :returns: ``None``
        """
        payload = {"name": "main", "_links": {}}
        _BranchSchema.from_dict(payload)
        self.assertEqual(payload, {"name": "main", "_links": {}})
        return

    def test_to_dict_emits_wire_name(self) -> None:
        """
            Verifies :meth:`to_dict` emits the wire key and not the Python name.

            :returns: ``None``
        """
        emitted = _BranchSchema(name="main", links={"html": "h"}, odata_type="#x").to_dict()
        self.assertEqual(emitted, {"name": "main", "_links": {"html": "h"}, "@odata.type": "#x"})
        return

    def test_round_trip(self) -> None:
        """
            Verifies ``from_dict(to_dict())`` gives an equal object.

            :returns: ``None``
        """
        original = _BranchSchema(name="main", links={"self": "s"})
        self.assertEqual(_BranchSchema.from_dict(original.to_dict()), original)
        return

    def test_field_repr_shows_wire_name(self) -> None:
        """
            Verifies the descriptor repr names the wire key, and is unchanged without one.

            :returns: ``None``
        """
        self.assertEqual(repr(Field(dict, wire_name="_links")), "Field(dict, optional, wire_name='_links')")
        self.assertEqual(repr(Field(int)), "Field(int, optional)")
        return


if __name__ == "__main__":
    unittest.main()
