# Candidatos de frutas y hortalizas

Fase 3, día 1. Catálogo del bronze leído el 30 de noviembre de 2026.

| Lado | Frutas | Hortalizas | Total |
|---|---|---|---|
| Consumidor | 22 | 26 | 48 |
| Mayorista | 38 | 48 | 86 |

47 nombres están en los dos lados. Aceituna está solo en el consumidor. El mayorista tiene 39 productos que el consumidor no publica.

El nombre del consumidor es el texto anterior a `|`. Las 12 etiquetas de aceituna (amarga, negra y sevillana, cada una en cuatro grados) cuentan como un producto. `Arándano (blue)` se deja así: los dos lados usan ese texto.

En el consumidor todas las frutas están en `$/kilo`. En las hortalizas la unidad es `$/kilo`, `$/unidad`, o las dos (cebolla, pepino ensalada, sandía, zanahoria y zapallo italiano). En el mayorista el precio es de la unidad de comercialización. La tabla muestra la más frecuente y cuántas distintas hay. El listado completo, con cada unidad, está en `docs/cruce-candidatos.csv`.

El factor para pasar esa unidad a kilos es el día 2. Un nombre igual no cierra el cruce: camote es un producto mayorista y, en el consumidor, una variedad de zapallo.

| Producto | Grupo | Consumidor | Mayorista | Unidad consumidor | Unidad modal mayorista | Unidades mayorista |
|---|---|---|---|---|---|---|
| Arándano (blue) | Frutas | sí | sí | $/kilo | $/bandeja 2 kilos | 8 |
| Cereza | Frutas | sí | sí | $/kilo | $/bandeja 10 kilos | 27 |
| Chirimoya | Frutas | sí | sí | $/kilo | $/kilo (en caja de 15 kilos) | 22 |
| Ciruela | Frutas | sí | sí | $/kilo | $/caja 18 kilos granel | 25 |
| Damasco | Frutas | sí | sí | $/kilo | $/caja 18 kilos granel | 32 |
| Durazno | Frutas | sí | sí | $/kilo | $/caja 18 kilos empedrada | 44 |
| Frambuesa | Frutas | sí | sí | $/kilo | $/bandeja 2 kilos | 6 |
| Frutilla | Frutas | sí | sí | $/kilo | $/bandeja 7 kilos | 6 |
| Kiwi | Frutas | sí | sí | $/kilo | $/kilo (en caja de 18 kilos) | 24 |
| Limón | Frutas | sí | sí | $/kilo | $/malla 18 kilos | 29 |
| Mandarina | Frutas | sí | sí | $/kilo | $/bandeja 10 kilos | 35 |
| Mango | Frutas | sí | sí | $/kilo | $/bandeja 4 kilos | 8 |
| Manzana | Frutas | sí | sí | $/kilo | $/bins (400 kilos) | 25 |
| Maracuyá | Frutas | sí | sí | $/kilo | $/caja 20 kilos | 3 |
| Naranja | Frutas | sí | sí | $/kilo | $/kilo (en caja de 20 kilos) | 34 |
| Nectarín | Frutas | sí | sí | $/kilo | $/caja 18 kilos empedrada | 44 |
| Palta | Frutas | sí | sí | $/kilo | $/kilo (en caja de 17 kilos) | 23 |
| Pera | Frutas | sí | sí | $/kilo | $/bins (430 kilos) | 30 |
| Plátano | Frutas | sí | sí | $/kilo | $/caja 20 kilos | 4 |
| Tuna | Frutas | sí | sí | $/kilo | $/caja 18 kilos | 5 |
| Uva | Frutas | sí | sí | $/kilo | $/caja 20 kilos | 24 |
| Aceituna | Frutas | sí |  | $/kilo |  |  |
| Babaco | Frutas |  | sí |  | $/caja 9 unidades | 4 |
| Breva | Frutas |  | sí |  | $/bandeja 5 kilos | 5 |
| Caqui | Frutas |  | sí |  | $/bins (450 kilos) | 38 |
| Coco | Frutas |  | sí |  | $/malla 20 unidades | 9 |
| Feijoa | Frutas |  | sí |  | $/kilo (en caja de 15 kilos) | 3 |
| Granada | Frutas |  | sí |  | $/bandeja 10 kilos granel | 25 |
| Guayaba | Frutas |  | sí |  | $/kilo | 3 |
| Higo | Frutas |  | sí |  | $/bandeja 7 kilos | 13 |
| Lúcuma | Frutas |  | sí |  | $/kilo (en caja de 15 kilos) | 5 |
| Membrillo | Frutas |  | sí |  | $/bins (450 kilos) | 12 |
| Mora | Frutas |  | sí |  | $/bandeja 2 kilos | 7 |
| Níspero | Frutas |  | sí |  | $/kilo (en caja de 18 kilos) | 24 |
| Papaya | Frutas |  | sí |  | $/kilo (en caja de 15 kilos) | 14 |
| Pera asiática | Frutas |  | sí |  | $/caja 20 kilos granel | 13 |
| Piña | Frutas |  | sí |  | $/caja 12 unidades | 11 |
| Pomelo | Frutas |  | sí |  | $/kilo (en caja de 14 kilos) | 11 |
| Tumbo | Frutas |  | sí |  | $/kilo | 1 |
| Ajo | Hortalizas | sí | sí | $/unidad | $/caja 10 kilos | 14 |
| Alcachofa | Hortalizas | sí | sí | $/unidad | $/cien | 14 |
| Apio | Hortalizas | sí | sí | $/unidad | $/docena de matas | 4 |
| Arveja Verde | Hortalizas | sí | sí | $/kilo | $/saco 30 kilos | 8 |
| Brócoli | Hortalizas | sí | sí | $/unidad | $/unidad | 4 |
| Cebolla | Hortalizas | sí | sí | $/kilo, $/unidad | $/malla 18 kilos | 17 |
| Choclo | Hortalizas | sí | sí | $/unidad | $/cien | 13 |
| Coliflor | Hortalizas | sí | sí | $/unidad | $/unidad | 3 |
| Espinaca | Hortalizas | sí | sí | $/kilo | $/cuna 10 kilos | 12 |
| Espárragos | Hortalizas | sí | sí | $/kilo | $/kilo | 11 |
| Haba | Hortalizas | sí | sí | $/kilo | $/saco 30 kilos | 12 |
| Lechuga | Hortalizas | sí | sí | $/unidad | $/cien | 11 |
| Locoto | Hortalizas | sí | sí | $/unidad | $/caja 20 kilos | 3 |
| Melón | Hortalizas | sí | sí | $/unidad | $/unidad | 17 |
| Papa | Hortalizas | sí | sí | $/kilo | $/saco 25 kilos | 10 |
| Pepino dulce | Hortalizas | sí | sí | $/kilo | $/caja 18 kilos | 8 |
| Pepino ensalada | Hortalizas | sí | sí | $/unidad, $/kilo | $/cien | 11 |
| Pimiento | Hortalizas | sí | sí | $/unidad | $/caja 15 kilos | 14 |
| Poroto granado | Hortalizas | sí | sí | $/kilo | $/saco 30 kilos | 11 |
| Poroto verde | Hortalizas | sí | sí | $/kilo | $/saco 30 kilos | 12 |
| Repollo | Hortalizas | sí | sí | $/unidad | $/unidad | 2 |
| Sandia | Hortalizas | sí | sí | $/unidad, $/kilo | $/unidad | 4 |
| Tomate | Hortalizas | sí | sí | $/kilo | $/caja 18 kilos | 17 |
| Zanahoria | Hortalizas | sí | sí | $/kilo, $/unidad | $/mil (volumen en unidades) | 10 |
| Zapallo | Hortalizas | sí | sí | $/kilo | $/kilo (volumen en unidades) | 4 |
| Zapallo italiano | Hortalizas | sí | sí | $/unidad, $/kilo | $/cien | 9 |
| Acelga | Hortalizas |  | sí |  | $/docena de atados | 12 |
| Achicoria | Hortalizas |  | sí |  | $/cien | 4 |
| Ají | Hortalizas |  | sí |  | $/kilo | 12 |
| Albahaca | Hortalizas |  | sí |  | $/cien matas | 5 |
| Berenjena | Hortalizas |  | sí |  | $/caja 60 unidades | 10 |
| Betarraga | Hortalizas |  | sí |  | $/mil (volumen en unidades) | 12 |
| Bruselas (repollito) | Hortalizas |  | sí |  | $/malla 20 kilos | 4 |
| Caigua | Hortalizas |  | sí |  | $/caja 15 kilos | 4 |
| Camote | Hortalizas |  | sí |  | $/malla 20 kilos | 7 |
| Cebollín | Hortalizas |  | sí |  | $/paquete 36 unidades | 7 |
| Cebollín baby | Hortalizas |  | sí |  | $/paquete 1,5 a 2 kilos | 3 |
| Ciboulette | Hortalizas |  | sí |  | $/docena de atados | 3 |
| Cilantro | Hortalizas |  | sí |  | $/docena de atados | 14 |
| Corazón de apio | Hortalizas |  | sí |  | $/docena de matas | 2 |
| Fruto del paraíso | Hortalizas |  | sí |  | $/caja 20 kilos empedrada | 6 |
| Jengibre | Hortalizas |  | sí |  | $/caja 13 kilos | 2 |
| Orégano | Hortalizas |  | sí |  | $/docena de atados | 1 |
| Perejil | Hortalizas |  | sí |  | $/docena de atados | 13 |
| Puerro | Hortalizas |  | sí |  | $/mil (volumen en unidades) | 7 |
| Rabanito | Hortalizas |  | sí |  | $/mil (volumen en unidades) | 6 |
| Ramas de apio | Hortalizas |  | sí |  | $/paquete | 2 |
| Rábano | Hortalizas |  | sí |  | $/cien | 3 |
