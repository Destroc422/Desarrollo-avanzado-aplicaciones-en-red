"""Add taste profiles and populate the house cocktail menu."""

import json
from unicodedata import combining, normalize

import sqlalchemy as sa
from alembic import op


revision = "20261201_0003"
down_revision = "20261110_0002"
branch_labels = None
depends_on = None


# Ingredient entries contain the name, quantity, unit and COP cost per unit.
MENU = (
    (
        "Mojito", "Ron", "smooth", 26000,
        "Ron blanco, hierbabuena y limón con un toque de soda. Ligero y refrescante.",
        "Mezcla el limón y el almíbar con la hierbabuena. Agrega ron y hielo, y termina con soda.",
        "mojito", "Mojito en vaso alto con hielo, hojas de hierbabuena y limón.",
        (("Ron blanco", 45, "ml", 120), ("Jugo de limón", 25, "ml", 45),
         ("Almíbar simple", 15, "ml", 15), ("Hierbabuena", 8, "hojas", 35),
         ("Soda", 60, "ml", 15)),
    ),
    (
        "Margarita", "Tequila", "strong", 32000,
        "Tequila blanco y licor de naranja con limón fresco y un borde de sal.",
        "Escarcha la copa con sal. Agita el tequila, el licor y el jugo con hielo y cuela en la copa.",
        "margarita", "Margarita de color claro en una copa con borde de sal y limón.",
        (("Tequila blanco", 50, "ml", 170), ("Licor de naranja", 25, "ml", 120),
         ("Jugo de limón", 25, "ml", 45), ("Sal", 2, "g", 20)),
    ),
    (
        "Piña Colada", "Ron", "sweet", 29000,
        "El clásico tropical de ron blanco, piña y crema de coco, de textura cremosa.",
        "Licúa el ron, el jugo y la crema de coco con hielo hasta que la mezcla esté cremosa.",
        "pina-colada", "Piña colada cremosa servida con una cuña de piña.",
        (("Ron blanco", 45, "ml", 120), ("Jugo de piña", 90, "ml", 40),
         ("Crema de coco", 30, "ml", 70)),
    ),
    (
        "Daiquirí", "Ron", "sweet", 25000,
        "Ron blanco y almíbar con un toque de limón que equilibra el dulzor.",
        "Agita todos los ingredientes con hielo y cuela en una copa fría.",
        "daiquiri", "Daiquirí de color amarillo pálido en una copa baja con tallo.",
        (("Ron blanco", 50, "ml", 120), ("Jugo de limón", 25, "ml", 45),
         ("Almíbar simple", 20, "ml", 15)),
    ),
    (
        "Caipiriña", "Cachaça", "strong", 27000,
        "Cachaça brasileña con limón macerado y azúcar, de sabor cítrico intenso.",
        "Machaca el limón con el azúcar, agrega hielo y cachaça, y remueve.",
        "caipirina", "Caipiriña en un vaso corto con hielo y trozos de limón verde.",
        (("Cachaça", 50, "ml", 145), ("Limón", 1, "unidad", 1000),
         ("Azúcar", 12, "g", 15)),
    ),
    (
        "Cuba Libre", "Ron", "sweet", 24000,
        "Ron dorado y gaseosa de cola con limón fresco, dulce y burbujeante.",
        "Vierte el ron y el limón sobre hielo, completa con cola y mezcla suavemente.",
        "cuba-libre", "Cuba Libre oscuro en vaso alto con cubos de hielo y limón.",
        (("Ron dorado", 45, "ml", 130), ("Gaseosa de cola", 120, "ml", 12),
         ("Jugo de limón", 15, "ml", 45)),
    ),
    (
        "Gin Tonic", "Ginebra", "smooth", 30000,
        "Ginebra con agua tónica y limón, de final ligero y aromático.",
        "Vierte la ginebra y la tónica en una copa con hielo y termina con el limón.",
        "gin-tonic", "Gin Tonic transparente con hielo y una rodaja de limón.",
        (("Ginebra", 45, "ml", 180), ("Agua tónica", 150, "ml", 25),
         ("Rodaja de limón", 1, "unidad", 350)),
    ),
    (
        "Aperol Spritz", "Aperitivos", "smooth", 34000,
        "Prosecco, Aperol y soda con una rodaja de naranja. Fresco y ligeramente amargo.",
        "Sirve el prosecco, el Aperol y la soda sobre hielo. Agrega la rodaja de naranja.",
        "aperol-spritz", "Aperol Spritz naranja en copa de vino con hielo y naranja.",
        (("Prosecco", 90, "ml", 105), ("Aperol", 60, "ml", 140),
         ("Soda", 30, "ml", 15), ("Rodaja de naranja", 1, "unidad", 450)),
    ),
    (
        "Negroni", "Ginebra", "strong", 35000,
        "Ginebra, Campari y vermut rojo en partes iguales, con un final amargo y cítrico.",
        "Remueve la ginebra, el Campari y el vermut con hielo. Sirve con piel de naranja.",
        "negroni", "Negroni rojo en vaso bajo, con hielo y piel de naranja.",
        (("Ginebra", 30, "ml", 180), ("Campari", 30, "ml", 170),
         ("Vermut rojo", 30, "ml", 105), ("Piel de naranja", 1, "tira", 300)),
    ),
    (
        "Old Fashioned", "Whisky", "strong", 36000,
        "Bourbon con almíbar y unas gotas de amargo de Angostura, aromatizado con naranja.",
        "Remueve el bourbon, el almíbar y la Angostura con hielo. Sirve con piel de naranja.",
        "old-fashioned", "Old Fashioned de color ámbar con un cubo de hielo y piel de naranja.",
        (("Bourbon", 60, "ml", 230), ("Almíbar simple", 7, "ml", 15),
         ("Amargo de Angostura", 2, "ml", 450), ("Piel de naranja", 1, "tira", 300)),
    ),
)


def _normalized_name(name: str) -> str:
    folded = normalize("NFKD", name.casefold())
    return " ".join("".join(char for char in folded if not combining(char)).split())


def upgrade() -> None:
    connection = op.get_bind()
    columns = {column["name"] for column in sa.inspect(connection).get_columns("cocktails")}
    if "taste_profile" not in columns:
        op.add_column("cocktails", sa.Column("taste_profile", sa.String(6)))

    cocktails = sa.Table("cocktails", sa.MetaData(), autoload_with=connection)
    existing_ids = {}
    for cocktail_id, name in connection.execute(sa.select(cocktails.c.id, cocktails.c.name)):
        existing_ids.setdefault(_normalized_name(name), []).append(cocktail_id)

    for name, category, profile, price, description, instructions, image_stem, image_alt, ingredients in MENU:
        matches = existing_ids.get(_normalized_name(name))
        if matches:
            connection.execute(
                cocktails.update()
                .where(cocktails.c.id.in_(matches), cocktails.c.taste_profile.is_(None))
                .values(taste_profile=profile)
            )
            continue

        ingredient_details = [
            {"name": ingredient_name, "quantity": quantity, "unit": unit, "unit_cost_cop": unit_cost}
            for ingredient_name, quantity, unit, unit_cost in ingredients
        ]
        connection.execute(
            cocktails.insert().values(
                name=name,
                category=category,
                taste_profile=profile,
                price_cop=price,
                description=description,
                instructions=instructions,
                ingredients=json.dumps(ingredient_details, ensure_ascii=False),
                estimated_cost_cop=sum(quantity * unit_cost for _, quantity, _, unit_cost in ingredients),
                image=f"/catalog-images/{image_stem}.webp",
                image_alt=image_alt,
                is_available=True,
            )
        )


def downgrade() -> None:
    # Keep catalog records and their IDs because customers may have ordered them.
    op.drop_column("cocktails", "taste_profile")
