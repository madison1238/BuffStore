from flask_wtf import FlaskForm
from wtforms import (
    BooleanField,
    DecimalField,
    IntegerField,
    SelectField,
    StringField,
    SubmitField,
    TextAreaField,
)
from wtforms.validators import DataRequired, InputRequired, Length, NumberRange

from app.services.catalog_service import CATALOG_CATEGORIES


class ProductForm(FlaskForm):
    """Form for creating and editing bookstore products."""

    name = StringField(
        "Product Name",
        validators=[
            DataRequired(message="Product name is required."),
            Length(min=2, max=150, message="Name must be between 2 and 150 characters."),
        ],
    )
    description = TextAreaField(
        "Description",
        validators=[Length(max=2000, message="Description is too long.")],
    )
    price = DecimalField(
        "Price ($)",
        places=2,
        validators=[
            InputRequired(message="Price is required."),
            NumberRange(min=0, message="Price cannot be negative."),
        ],
    )
    category = SelectField(
        "Category",
        choices=[(cat, cat) for cat in CATALOG_CATEGORIES],
        validators=[DataRequired(message="Category is required.")],
    )
    inventory_quantity = IntegerField(
        "Inventory Quantity",
        validators=[
            InputRequired(message="Inventory quantity is required."),
            NumberRange(min=0, message="Inventory quantity cannot be negative."),
        ],
    )
    is_active = BooleanField("Active (available for purchase)", default=True)
    submit = SubmitField("Save Product")
