# -*- coding: utf-8 -*-
"""
Menú completo de Kuro Sushi, transcrito de las imágenes del menú físico.
Estructura: categorías -> items (id, nombre, precio, descripción)
Los ids son fijos y cortos para que el cliente los seleccione por WhatsApp.
"""

MENU = {
    "1": {
        "nombre": "ENTRADAS",
        "items": [
            {"id": "1.1", "nombre": "Kushiague - Queso manchego (3 pzas)", "precio": 85,
             "desc": "Brochetas japonesas fritas, empanizadas en panko."},
            {"id": "1.2", "nombre": "Kushiague - Plátano con queso manchego (3 pzas)", "precio": 89,
             "desc": "Brochetas japonesas fritas, empanizadas en panko."},
            {"id": "1.3", "nombre": "Kushiague - Camarones con queso manchego (3 pzas)", "precio": 99,
             "desc": "Brochetas japonesas fritas, empanizadas en panko."},
            {"id": "1.4", "nombre": "Bola de Fuego - Pollo", "precio": 89,
             "desc": "Bola de arroz empanizada con panko, queso crema, aguacate y surimi."},
            {"id": "1.5", "nombre": "Bola de Fuego - Res", "precio": 99,
             "desc": "Bola de arroz empanizada con panko, queso crema, aguacate y surimi."},
            {"id": "1.6", "nombre": "Bola de Fuego - Camarón", "precio": 99,
             "desc": "Bola de arroz empanizada con panko, queso crema, aguacate y surimi."},
            {"id": "1.7", "nombre": "Bola de Fuego - Mixto", "precio": 99,
             "desc": "Bola de arroz empanizada con panko, queso crema, aguacate y surimi."},
            {"id": "1.8", "nombre": "Tazón Bambú", "precio": 95,
             "desc": "Arroz, guiso de camarón con surimi, aguacate, crema de nuez y aderezo chipotle."},
        ],
    },
    "2": {
        "nombre": "CLÁSICOS (10 piezas)",
        "items": [
            {"id": "2.1", "nombre": "California Roll", "precio": 139, "desc": "Camarón, aguacate, pepino, queso crema y surimi. Ajonjolí y aderezo chipotle."},
            {"id": "2.2", "nombre": "Filadelfia Roll", "precio": 149, "desc": "Salmón, aguacate, queso crema. Ajonjolí y aderezo chipotle."},
            {"id": "2.3", "nombre": "Mar y Tierra", "precio": 155, "desc": "Camarón, surimi, pollo, queso manchego y aguacate. Ajonjolí y aderezo chipotle."},
            {"id": "2.4", "nombre": "Dragón Roll", "precio": 135, "desc": "Surimi, camarón, aguacate y chiles toreados. Ajonjolí y salsa de tamarindo."},
            {"id": "2.5", "nombre": "Jaguar Roll", "precio": 149, "desc": "Camarón cocido, salmón con salsa spicy, aguacate, queso crema y topping."},
            {"id": "2.6", "nombre": "California Kani", "precio": 125, "desc": "Surimi, aguacate y pepino. Ajonjolí y salsa tampico."},
            {"id": "2.7", "nombre": "Kakiage Roll (vegetariano)", "precio": 125, "desc": "Zanahoria, pepino, aguacate y queso crema. Ajonjolí y salsa de tamarindo."},
            {"id": "2.8", "nombre": "Pastor Roll", "precio": 135, "desc": "Carne al pastor, queso manchego, piña y aguacate. Ajonjolí y salsa guacamole picante."},
            {"id": "2.9", "nombre": "Niku Roll", "precio": 145, "desc": "Carne de res, camarón y queso manchego. Ajonjolí y aderezo chipotle."},
            {"id": "2.10", "nombre": "Tori Roll", "precio": 139, "desc": "Camarón empanizado, queso crema y aguacate. Ajonjolí y salsa guacamole picante."},
        ],
    },
    "3": {
        "nombre": "EMPANIZADOS (10 piezas)",
        "items": [
            {"id": "3.1", "nombre": "California Roll", "precio": 145, "desc": "Camarón, aguacate, pepino, queso crema y surimi. Ajonjolí y aderezo chipotle."},
            {"id": "3.2", "nombre": "California Kani", "precio": 135, "desc": "Surimi, aguacate y pepino. Ajonjolí y salsa tampico."},
            {"id": "3.3", "nombre": "Manchego Roll", "precio": 149, "desc": "Carne de res y aguacate. Queso manchego gratinado, ajonjolí y salsa de tamarindo."},
            {"id": "3.4", "nombre": "Mar y Tierra", "precio": 165, "desc": "Camarón, surimi, pollo, queso manchego y aguacate. Ajonjolí y aderezo de chipotle."},
            {"id": "3.5", "nombre": "Jaguar Roll", "precio": 159, "desc": "Camarón cocido, salmón con salsa spicy, aguacate, queso crema y topping."},
            {"id": "3.6", "nombre": "Amigo Especial", "precio": 150, "desc": "Camarón tempura, aguacate, queso crema y surimi. Ajonjolí y salsa tampico."},
            {"id": "3.7", "nombre": "Kakiage Roll (vegetariano)", "precio": 135, "desc": "Zanahoria, pepino, aguacate y queso crema. Ajonjolí y aderezo de tamarindo."},
            {"id": "3.8", "nombre": "Pastor Roll", "precio": 145, "desc": "Carne al pastor, queso manchego, piña y aguacate. Ajonjolí y salsa guacamole picante."},
            {"id": "3.9", "nombre": "Niku Roll", "precio": 155, "desc": "Carne de res, camarón y queso manchego. Ajonjolí y aderezo chipotle."},
            {"id": "3.10", "nombre": "Chicken Roll", "precio": 135, "desc": "Pollo, aguacate, queso crema philadelphia. Ajonjolí y salsa de guacamole picante."},
        ],
    },
    "4": {
        "nombre": "FORRADOS Y ESPECIALES (10 piezas)",
        "items": [
            {"id": "4.1", "nombre": "Hawaiian Roll", "precio": 135, "desc": "Surimi, piña, aguacate, pepino y queso crema. Salsa de tamarindo, forrado de alga nori."},
            {"id": "4.2", "nombre": "Banana Roll", "precio": 155, "desc": "Camarón empanizado, aguacate y queso crema, forrado de plátano. Salsa tampico y salsa de anguila."},
            {"id": "4.3", "nombre": "Siracha Roll", "precio": 159, "desc": "Camarón empanizado, zanahoria, pepino y queso crema. Queso manchego gratinado y salsa siracha."},
            {"id": "4.4", "nombre": "Bambú Roll", "precio": 139, "desc": "Surimi, camarón empanizado, aguacate y queso crema. Capeado, aderezo Bambú y ajonjolí."},
            {"id": "4.5", "nombre": "Salmón Especial", "precio": 179, "desc": "Aguacate, pepino y queso crema, forrado de salmón. Salsa de anguila y ajonjolí."},
            {"id": "4.6", "nombre": "Evocado Roll", "precio": 169, "desc": "Camarón, queso crema, plátano, forrado de aguacate. Aderezo chipotle y ajonjolí."},
            {"id": "4.7", "nombre": "Dori Roll", "precio": 149, "desc": "Pollo, aguacate, bistec, queso manchego. Doritos, chiles toreados y aderezo ranch especial."},
            {"id": "4.8", "nombre": "Ocean Roll", "precio": 150, "desc": "Pulpo, queso crema y aguacate, forrado de surimi. Salsa tampico y salsa de anguila."},
            {"id": "4.9", "nombre": "Taki Flamin Roll", "precio": 149, "desc": "Pollo, aguacate, bistec, queso manchego. Takis Flamin Hot y aderezo ranch especial."},
            {"id": "4.10", "nombre": "Coco Roll", "precio": 145, "desc": "Surimi empanizado, aguacate y queso crema, forrado de queso crema. Coco tostado y salsa de tamarindo."},
            {"id": "4.11", "nombre": "Cheese Roll", "precio": 165, "desc": "Camarón, aguacate, surimi, forrado de queso manchego. Salsa chipotle y ajonjolí."},
        ],
    },
    "5": {
        "nombre": "EXTRAS - Salsas y Aderezos",
        "items": [
            {"id": "5.1", "nombre": "Salsa de Anguila", "precio": 19, "desc": ""},
            {"id": "5.2", "nombre": "Salsa de Soya", "precio": 15, "desc": ""},
            {"id": "5.3", "nombre": "Chiles Toreados", "precio": 20, "desc": ""},
            {"id": "5.4", "nombre": "Aderezo Chipotle", "precio": 19, "desc": ""},
            {"id": "5.5", "nombre": "Salsa Siracha", "precio": 19, "desc": ""},
            {"id": "5.6", "nombre": "Salsa de Tamarindo", "precio": 19, "desc": ""},
            {"id": "5.7", "nombre": "Salsa Mango Habanero", "precio": 19, "desc": ""},
            {"id": "5.8", "nombre": "Aderezo Ranch", "precio": 19, "desc": ""},
            {"id": "5.9", "nombre": "Salsa de Guacamole", "precio": 19, "desc": ""},
        ],
    },
}


def get_item_by_id(item_id):
    for cat in MENU.values():
        for item in cat["items"]:
            if item["id"] == item_id:
                return item
    return None


def get_category(cat_id):
    return MENU.get(cat_id)
