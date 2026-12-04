from __future__ import annotations

import json
import os
from abc import ABC, abstractmethod
from typing import Dict, Generic, List, Optional, TypeVar


# ==========================================
# 1. EXCEPCIONES PERSONALIZADAS Y VALIDACIÓN
# ==========================================
class RefugioError(Exception):
    """Excepción base del dominio del refugio."""


class DatoInvalidoError(RefugioError):
    """Se lanza cuando un dato de entrada no cumple las reglas de negocio."""


class StockInsuficienteError(RefugioError):
    """Se lanza cuando no hay suficiente recurso disponible para una actividad."""


class ElementoNoEncontradoError(RefugioError):
    """Se lanza cuando no se encuentra un registro por su ID."""


def validar_texto_no_vacio(valor: str, campo: str) -> str:
    if not isinstance(valor, str) or not valor.strip():
        raise DatoInvalidoError(f"El campo '{campo}' no puede estar vacío.")
    return valor.strip()


def validar_positivo(numero: float, campo: str, permitir_cero: bool = False) -> float:
    try:
        val = float(numero)
    except (TypeError, ValueError) as exc:
        raise DatoInvalidoError(f"El campo '{campo}' debe ser numérico.") from exc

    if permitir_cero:
        if val < 0:
            raise DatoInvalidoError(f"El campo '{campo}' no puede ser negativo.")
    else:
        if val <= 0:
            raise DatoInvalidoError(f"El campo '{campo}' debe ser mayor que cero.")
    return val


# ==========================================
# 2. CLASE GENÉRICA (GENERICIDAD)
# ==========================================
T = TypeVar("T")


class Repositorio(Generic[T]):
    """Contenedor genérico indexado por ID para gestionar entidades de forma tipada."""

    def __init__(self) -> None:
        self._items: Dict[str, T] = {}

    def agregar(self, id_item: str, item: T) -> None:
        id_limpio = validar_texto_no_vacio(id_item, "id_item")
        if id_limpio in self._items:
            raise DatoInvalidoError(f"Ya existe un elemento con ID '{id_limpio}'.")
        self._items[id_limpio] = item

    def obtener(self, id_item: str) -> T:
        if id_item not in self._items:
            raise ElementoNoEncontradoError(f"No se encontró el elemento con ID '{id_item}'.")
        return self._items[id_item]

    def eliminar(self, id_item: str) -> T:
        item = self.obtener(id_item)
        del self._items[id_item]
        return item

    def listar(self) -> List[T]:
        return list(self._items.values())

    def limpiar(self) -> None:
        self._items.clear()

    def __len__(self) -> int:
        return len(self._items)


# ==========================================
# 3. COMPOSICIÓN: FICHA MÉDICA Y ANIMAL
# ==========================================
class FichaMedica:
    """Parte compuesta por Animal: registra estado sanitario y observaciones."""

    def __init__(self, peso_kg: float, vacunado: bool = False, observaciones: Optional[List[str]] = None) -> None:
        self._peso_kg = 0.0
        self._vacunado = False
        self._observaciones: List[str] = []
        self.peso_kg = peso_kg
        self.vacunado = vacunado
        if observaciones:
            for obs in observaciones:
                self.agregar_observacion(obs)

    @property
    def peso_kg(self) -> float:
        return self._peso_kg

    @peso_kg.setter
    def peso_kg(self, valor: float) -> None:
        self._peso_kg = validar_positivo(valor, "peso_kg")

    @property
    def vacunado(self) -> bool:
        return self._vacunado

    @vacunado.setter
    def vacunado(self, estado: bool) -> None:
        self._vacunado = bool(estado)

    @property
    def observaciones(self) -> List[str]:
        return list(self._observaciones)

    def agregar_observacion(self, texto: str) -> None:
        self._observaciones.append(validar_texto_no_vacio(texto, "observación"))

    def to_dict(self) -> dict:
        return {
            "peso_kg": self._peso_kg,
            "vacunado": self._vacunado,
            "observaciones": list(self._observaciones),
        }

    @classmethod
    def from_dict(cls, data: dict) -> FichaMedica:
        return cls(
            peso_kg=data["peso_kg"],
            vacunado=data.get("vacunado", False),
            observaciones=data.get("observaciones", []),
        )


class Animal:
    """Representa un animal residente en el refugio con su FichaMedica (composición)."""

    def __init__(
        self,
        id_animal: str,
        nombre: str,
        especie: str,
        peso_kg: float,
        vacunado: bool = False,
        observaciones: Optional[List[str]] = None,
    ) -> None:
        self._id = validar_texto_no_vacio(id_animal, "id_animal")
        self._nombre = ""
        self._especie = ""
        self.nombre = nombre
        self.especie = especie
        # Composición: FichaMedica se crea y pertenece al ciclo de vida del Animal
        self._ficha_medica = FichaMedica(peso_kg, vacunado, observaciones)

    @property
    def id_animal(self) -> str:
        return self._id

    @property
    def nombre(self) -> str:
        return self._nombre

    @nombre.setter
    def nombre(self, valor: str) -> None:
        self._nombre = validar_texto_no_vacio(valor, "nombre")

    @property
    def especie(self) -> str:
        return self._especie

    @especie.setter
    def especie(self, valor: str) -> None:
        self._especie = validar_texto_no_vacio(valor, "especie")

    @property
    def ficha_medica(self) -> FichaMedica:
        return self._ficha_medica

    def to_dict(self) -> dict:
        return {
            "id": self._id,
            "nombre": self._nombre,
            "especie": self._especie,
            "ficha_medica": self._ficha_medica.to_dict(),
        }

    @classmethod
    def from_dict(cls, data: dict) -> Animal:
        ficha = FichaMedica.from_dict(data["ficha_medica"])
        return cls(
            id_animal=data["id"],
            nombre=data["nombre"],
            especie=data["especie"],
            peso_kg=ficha.peso_kg,
            vacunado=ficha.vacunado,
            observaciones=ficha.observaciones,
        )

    def __str__(self) -> str:
        vac = "Sí" if self._ficha_medica.vacunado else "No"
        return (
            f"[{self._id}] {self._nombre} ({self._especie}) | "
            f"Peso: {self._ficha_medica.peso_kg} kg | Vacunado: {vac}"
        )


# ==========================================
# 4. CUIDADOR (ASOCIACIÓN CON ACTIVIDADES)
# ==========================================
class Cuidador:
    def __init__(self, id_cuidador: str, nombre: str, turno: str) -> None:
        self._id = validar_texto_no_vacio(id_cuidador, "id_cuidador")
        self._nombre = ""
        self._turno = ""
        self.nombre = nombre
        self.turno = turno

    @property
    def id_cuidador(self) -> str:
        return self._id

    @property
    def nombre(self) -> str:
        return self._nombre

    @nombre.setter
    def nombre(self, valor: str) -> None:
        self._nombre = validar_texto_no_vacio(valor, "nombre")

    @property
    def turno(self) -> str:
        return self._turno

    @turno.setter
    def turno(self, valor: str) -> None:
        self._turno = validar_texto_no_vacio(valor, "turno")

    def to_dict(self) -> dict:
        return {"id": self._id, "nombre": self._nombre, "turno": self._turno}

    @classmethod
    def from_dict(cls, data: dict) -> Cuidador:
        return cls(data["id"], data["nombre"], data["turno"])

    def __str__(self) -> str:
        return f"[{self._id}] {self._nombre} (Turno: {self._turno})"


# ==========================================
# 5. HERENCIA: RECURSOS DEL REFUGIO
# ==========================================
class Recurso(ABC):
    """Clase base abstracta para recursos consumibles del refugio."""

    def __init__(self, id_recurso: str, nombre: str, cantidad: float, unidad: str) -> None:
        self._id = validar_texto_no_vacio(id_recurso, "id_recurso")
        self._nombre = ""
        self._cantidad = 0.0
        self._unidad = ""
        self.nombre = nombre
        self.cantidad = cantidad
        self.unidad = unidad

    @property
    def id_recurso(self) -> str:
        return self._id

    @property
    def nombre(self) -> str:
        return self._nombre

    @nombre.setter
    def nombre(self, valor: str) -> None:
        self._nombre = validar_texto_no_vacio(valor, "nombre")

    @property
    def cantidad(self) -> float:
        return self._cantidad

    @cantidad.setter
    def cantidad(self, valor: float) -> None:
        self._cantidad = validar_positivo(valor, "cantidad", permitir_cero=True)

    @property
    def unidad(self) -> str:
        return self._unidad

    @unidad.setter
    def unidad(self, valor: str) -> None:
        self._unidad = validar_texto_no_vacio(valor, "unidad")

    def consumir(self, monto: float) -> None:
        cant = validar_positivo(monto, "cantidad a consumir")
        if cant > self._cantidad:
            raise StockInsuficienteError(
                f"Stock insuficiente de '{self._nombre}': disponible {self._cantidad} {self._unidad}, requerido {cant} {self._unidad}."
            )
        self._cantidad = round(self._cantidad - cant, 2)

    def reabastecer(self, monto: float) -> None:
        cant = validar_positivo(monto, "cantidad a reabastecer")
        self._cantidad = round(self._cantidad + cant, 2)

    @abstractmethod
    def tipo_recurso(self) -> str:
        pass

    def to_dict(self) -> dict:
        return {
            "tipo": self.tipo_recurso(),
            "id": self._id,
            "nombre": self._nombre,
            "cantidad": self._cantidad,
            "unidad": self._unidad,
        }

    @classmethod
    def from_dict(cls, data: dict) -> Recurso:
        tipo = data.get("tipo")
        if tipo == "alimento":
            return Alimento(
                id_recurso=data["id"],
                nombre=data["nombre"],
                cantidad=data["cantidad"],
                unidad=data["unidad"],
                tipo_animal=data.get("tipo_animal", "general"),
            )
        if tipo == "medicamento":
            return Medicamento(
                id_recurso=data["id"],
                nombre=data["nombre"],
                cantidad=data["cantidad"],
                unidad=data["unidad"],
                dosis_mg=data.get("dosis_mg", 10.0),
            )
        raise DatoInvalidoError(f"Tipo de recurso desconocido en JSON: '{tipo}'.")

    def __str__(self) -> str:
        return f"[{self._id}] ({self.tipo_recurso().upper()}) {self._nombre}: {self._cantidad} {self._unidad}"


class Alimento(Recurso):
    def __init__(self, id_recurso: str, nombre: str, cantidad: float, unidad: str, tipo_animal: str) -> None:
        super().__init__(id_recurso, nombre, cantidad, unidad)
        self._tipo_animal = ""
        self.tipo_animal = tipo_animal

    @property
    def tipo_animal(self) -> str:
        return self._tipo_animal

    @tipo_animal.setter
    def tipo_animal(self, valor: str) -> None:
        self._tipo_animal = validar_texto_no_vacio(valor, "tipo_animal")

    def tipo_recurso(self) -> str:
        return "alimento"

    def to_dict(self) -> dict:
        base = super().to_dict()
        base["tipo_animal"] = self._tipo_animal
        return base

    def __str__(self) -> str:
        return f"{super().__str__()} | Para: {self._tipo_animal}"


class Medicamento(Recurso):
    def __init__(self, id_recurso: str, nombre: str, cantidad: float, unidad: str, dosis_mg: float) -> None:
        super().__init__(id_recurso, nombre, cantidad, unidad)
        self._dosis_mg = 0.0
        self.dosis_mg = dosis_mg

    @property
    def dosis_mg(self) -> float:
        return self._dosis_mg

    @dosis_mg.setter
    def dosis_mg(self, valor: float) -> None:
        self._dosis_mg = validar_positivo(valor, "dosis_mg")

    def tipo_recurso(self) -> str:
        return "medicamento"

    def to_dict(self) -> dict:
        base = super().to_dict()
        base["dosis_mg"] = self._dosis_mg
        return base

    def __str__(self) -> str:
        return f"{super().__str__()} | Dosis: {self._dosis_mg} mg"


# ==========================================
# 6. HERENCIA Y ASOCIACIÓN: ACTIVIDADES DE CUIDADO
# ==========================================
class ActividadCuidado(ABC):
    """Clase base para actividades diarias de cuidado asociadas a un Animal y un Cuidador."""

    def __init__(
        self,
        id_actividad: str,
        descripcion: str,
        fecha: str,
        animal: Animal,
        cuidador: Cuidador,
        completada: bool = False,
    ) -> None:
        self._id = validar_texto_no_vacio(id_actividad, "id_actividad")
        self._descripcion = ""
        self._fecha = ""
        self.descripcion = descripcion
        self.fecha = fecha
        if not isinstance(animal, Animal) or not isinstance(cuidador, Cuidador):
            raise DatoInvalidoError("La actividad requiere un Animal y un Cuidador válidos.")
        self._animal = animal
        self._cuidador = cuidador
        self._completada = bool(completada)

    @property
    def id_actividad(self) -> str:
        return self._id

    @property
    def descripcion(self) -> str:
        return self._descripcion

    @descripcion.setter
    def descripcion(self, valor: str) -> None:
        self._descripcion = validar_texto_no_vacio(valor, "descripcion")

    @property
    def fecha(self) -> str:
        return self._fecha

    @fecha.setter
    def fecha(self, valor: str) -> None:
        self._fecha = validar_texto_no_vacio(valor, "fecha")

    @property
    def animal(self) -> Animal:
        return self._animal

    @property
    def cuidador(self) -> Cuidador:
        return self._cuidador

    @property
    def completada(self) -> bool:
        return self._completada

    @abstractmethod
    def tipo_actividad(self) -> str:
        pass

    @abstractmethod
    def ejecutar(self) -> str:
        pass

    def to_dict(self) -> dict:
        return {
            "tipo": self.tipo_actividad(),
            "id": self._id,
            "descripcion": self._descripcion,
            "fecha": self._fecha,
            "id_animal": self._animal.id_animal,
            "id_cuidador": self._cuidador.id_cuidador,
            "completada": self._completada,
        }

    def __str__(self) -> str:
        estado = "COMPLETADA" if self._completada else "PENDIENTE"
        return (
            f"[{self._id}] ({self.tipo_actividad().upper()} - {estado}) {self._fecha} | "
            f"Animal: {self._animal.nombre} | Cuidador: {self._cuidador.nombre} | {self._descripcion}"
        )


class Alimentacion(ActividadCuidado):
    def __init__(
        self,
        id_actividad: str,
        descripcion: str,
        fecha: str,
        animal: Animal,
        cuidador: Cuidador,
        recurso: Recurso,
        porcion: float,
        completada: bool = False,
    ) -> None:
        super().__init__(id_actividad, descripcion, fecha, animal, cuidador, completada)
        if not isinstance(recurso, Recurso):
            raise DatoInvalidoError("Debe asignarse un recurso válido para la alimentación.")
        self._recurso = recurso
        self._porcion = validar_positivo(porcion, "porcion")

    def tipo_actividad(self) -> str:
        return "alimentacion"

    def ejecutar(self) -> str:
        if self._completada:
            return f"La actividad '{self._id}' ya estaba completada."
        self._recurso.consumir(self._porcion)
        self._completada = True
        self._animal.ficha_medica.agregar_observacion(
            f"Alimentado ({self._porcion} {self._recurso.unidad} de {self._recurso.nombre}) por {self._cuidador.nombre}."
        )
        return (
            f"Alimentación '{self._id}' ejecutada: se consumieron {self._porcion} {self._recurso.unidad} "
            f"de '{self._recurso.nombre}' para {self._animal.nombre}."
        )

    def to_dict(self) -> dict:
        data = super().to_dict()
        data["id_recurso"] = self._recurso.id_recurso
        data["porcion"] = self._porcion
        return data


class RevisionVeterinaria(ActividadCuidado):
    def __init__(
        self,
        id_actividad: str,
        descripcion: str,
        fecha: str,
        animal: Animal,
        cuidador: Cuidador,
        diagnostico: str,
        marcar_vacunado: bool = False,
        completada: bool = False,
    ) -> None:
        super().__init__(id_actividad, descripcion, fecha, animal, cuidador, completada)
        self._diagnostico = validar_texto_no_vacio(diagnostico, "diagnostico")
        self._marcar_vacunado = bool(marcar_vacunado)

    def tipo_actividad(self) -> str:
        return "revision_veterinaria"

    def ejecutar(self) -> str:
        if self._completada:
            return f"La revisión '{self._id}' ya estaba completada."
        if self._marcar_vacunado:
            self._animal.ficha_medica.vacunado = True
        self._animal.ficha_medica.agregar_observacion(
            f"Revisión ({self._fecha}): {self._diagnostico} (Atendido por {self._cuidador.nombre})."
        )
        self._completada = True
        return f"Revisión veterinaria '{self._id}' registrada para {self._animal.nombre}: {self._diagnostico}."

    def to_dict(self) -> dict:
        data = super().to_dict()
        data["diagnostico"] = self._diagnostico
        data["marcar_vacunado"] = self._marcar_vacunado
        return data


# ==========================================
# 7. AGREGACIÓN Y PERSISTENCIA JSON: REFUGIO
# ==========================================
class Refugio:
    """Agrega animales, cuidadores, recursos y actividades; gestiona persistencia en JSON."""

    def __init__(self, nombre: str) -> None:
        self._nombre = validar_texto_no_vacio(nombre, "nombre_refugio")
        self.animales: Repositorio[Animal] = Repositorio()
        self.cuidadores: Repositorio[Cuidador] = Repositorio()
        self.recursos: Repositorio[Recurso] = Repositorio()
        self.actividades: Repositorio[ActividadCuidado] = Repositorio()

    @property
    def nombre(self) -> str:
        return self._nombre

    def guardar_json(self, ruta_archivo: str = "refugio_datos.json") -> None:
        payload = {
            "nombre_refugio": self._nombre,
            "animales": [a.to_dict() for a in self.animales.listar()],
            "cuidadores": [c.to_dict() for c in self.cuidadores.listar()],
            "recursos": [r.to_dict() for r in self.recursos.listar()],
            "actividades": [act.to_dict() for act in self.actividades.listar()],
        }
        with open(ruta_archivo, "w", encoding="utf-8") as archivo:
            json.dump(payload, archivo, ensure_ascii=False, indent=2)

    def cargar_json(self, ruta_archivo: str = "refugio_datos.json") -> None:
        if not os.path.exists(ruta_archivo):
            raise ElementoNoEncontradoError(f"No existe el archivo '{ruta_archivo}'.")
        try:
            with open(ruta_archivo, "r", encoding="utf-8") as archivo:
                data = json.load(archivo)
        except json.JSONDecodeError as exc:
            raise DatoInvalidoError("El archivo JSON está corrupto o mal formado.") from exc

        self._nombre = validar_texto_no_vacio(data.get("nombre_refugio", self._nombre), "nombre_refugio")
        self.animales.limpiar()
        self.cuidadores.limpiar()
        self.recursos.limpiar()
        self.actividades.limpiar()

        for a_data in data.get("animales", []):
            animal = Animal.from_dict(a_data)
            self.animales.agregar(animal.id_animal, animal)

        for c_data in data.get("cuidadores", []):
            cuidador = Cuidador.from_dict(c_data)
            self.cuidadores.agregar(cuidador.id_cuidador, cuidador)

        for r_data in data.get("recursos", []):
            recurso = Recurso.from_dict(r_data)
            self.recursos.agregar(recurso.id_recurso, recurso)

        for act_data in data.get("actividades", []):
            animal = self.animales.obtener(act_data["id_animal"])
            cuidador = self.cuidadores.obtener(act_data["id_cuidador"])
            tipo = act_data.get("tipo")
            if tipo == "alimentacion":
                recurso = self.recursos.obtener(act_data["id_recurso"])
                actividad: ActividadCuidado = Alimentacion(
                    id_actividad=act_data["id"],
                    descripcion=act_data["descripcion"],
                    fecha=act_data["fecha"],
                    animal=animal,
                    cuidador=cuidador,
                    recurso=recurso,
                    porcion=act_data["porcion"],
                    completada=act_data.get("completada", False),
                )
            elif tipo == "revision_veterinaria":
                actividad = RevisionVeterinaria(
                    id_actividad=act_data["id"],
                    descripcion=act_data["descripcion"],
                    fecha=act_data["fecha"],
                    animal=animal,
                    cuidador=cuidador,
                    diagnostico=act_data["diagnostico"],
                    marcar_vacunado=act_data.get("marcar_vacunado", False),
                    completada=act_data.get("completada", False),
                )
            else:
                raise DatoInvalidoError(f"Tipo de actividad desconocido: '{tipo}'.")
            self.actividades.agregar(actividad.id_actividad, actividad)


# ==========================================
# 8. DEMOSTRACIÓN Y MENÚ EJECUTABLE
# ==========================================
def cargar_datos_iniciales(refugio: Refugio) -> None:
    refugio.animales.agregar("A01", Animal("A01", "Toby", "Perro", 14.5, vacunado=True, observaciones=["Ingreso sano"]))
    refugio.animales.agregar("A02", Animal("A02", "Michi", "Gato", 4.1, vacunado=False, observaciones=["Requiere vacuna"]))

    refugio.cuidadores.agregar("C01", Cuidador("C01", "Lucía Quispe", "Mañana"))
    refugio.cuidadores.agregar("C02", Cuidador("C02", "Carlos Mamani", "Tarde"))

    refugio.recursos.agregar("R01", Alimento("R01", "Croquetas Premium", 10.0, "kg", "Perro"))
    refugio.recursos.agregar("R02", Medicamento("R02", "Antiparasitario", 5.0, "frascos", 250.0))

    act1 = Alimentacion(
        "ACT01", "Ración matinal", "2026-12-03",
        refugio.animales.obtener("A01"),
        refugio.cuidadores.obtener("C01"),
        refugio.recursos.obtener("R01"),
        porcion=1.5,
    )
    act2 = RevisionVeterinaria(
        "ACT02", "Chequeo general y vacunación", "2026-12-03",
        refugio.animales.obtener("A02"),
        refugio.cuidadores.obtener("C02"),
        diagnostico="Buen ánimo general",
        marcar_vacunado=True,
    )
    refugio.actividades.agregar(act1.id_actividad, act1)
    refugio.actividades.agregar(act2.id_actividad, act2)


def demostrar_excepciones(refugio: Refugio) -> None:
    print("\n--- Demostración de validaciones y excepciones ---")
    for caso_desc, accion in [
        ("Cantidad negativa en recurso", lambda: refugio.recursos.agregar("R99", Alimento("R99", "Pescado", -3, "kg", "Gato"))),
        ("Stock insuficiente al ejecutar", lambda: Alimentacion(
            "ACT99", "Consumo excesivo", "2026-12-03",
            refugio.animales.obtener("A01"),
            refugio.cuidadores.obtener("C01"),
            refugio.recursos.obtener("R01"),
            porcion=999.0,
        ).ejecutar()),
        ("ID inexistente", lambda: refugio.animales.obtener("NO_EXISTE")),
    ]:
        try:
            accion()
        except RefugioError as err:
            print(f"[OK Capturada] {caso_desc} -> {err}")


def menu() -> None:
    archivo_json = "refugio_datos.json"
    refugio = Refugio("Refugio Patitas Seguras")

    if os.path.exists(archivo_json):
        try:
            refugio.cargar_json(archivo_json)
            print(f"Datos cargados desde '{archivo_json}'.")
        except RefugioError as e:
            print(f"Error al cargar JSON ({e}), cargando datos iniciales.")
            cargar_datos_iniciales(refugio)
    else:
        cargar_datos_iniciales(refugio)

    while True:
        print(f"\n=== {refugio.nombre} ===")
        print("1. Listar animales y fichas médicas")
        print("2. Listar recursos y cuidadores")
        print("3. Listar actividades y ejecutar una pendiente")
        print("4. Registrar nuevo animal o recurso")
        print("5. Guardar en JSON / Recargar desde JSON")
        print("6. Probar validaciones y excepciones")
        print("0. Salir (guardando cambios)")

        opcion = input("Elige una opción: ").strip()
        try:
            if opcion == "1":
                for a in refugio.animales.listar():
                    print(" ", a)
                    for obs in a.ficha_medica.observaciones:
                        print(f"     * {obs}")
            elif opcion == "2":
                print("Recursos:")
                for r in refugio.recursos.listar():
                    print(" ", r)
                print("Cuidadores:")
                for c in refugio.cuidadores.listar():
                    print(" ", c)
            elif opcion == "3":
                for act in refugio.actividades.listar():
                    print(" ", act)
                id_act = input("ID de actividad a ejecutar (o Enter para omitir): ").strip()
                if id_act:
                    act_obj = refugio.actividades.obtener(id_act)
                    print(" ", act_obj.ejecutar())
            elif opcion == "4":
                sub = input("¿Registrar (A)nimal o (R)ecurso de alimento? [A/R]: ").strip().upper()
                if sub == "A":
                    id_a = input("ID: ")
                    nom_a = input("Nombre: ")
                    esp_a = input("Especie: ")
                    peso_a = input("Peso (kg): ")
                    animal = Animal(id_a, nom_a, esp_a, float(peso_a))
                    refugio.animales.agregar(animal.id_animal, animal)
                    print("Animal registrado.")
                elif sub == "R":
                    id_r = input("ID: ")
                    nom_r = input("Nombre: ")
                    cant_r = input("Cantidad: ")
                    uni_r = input("Unidad: ")
                    tipo_a = input("Tipo de animal: ")
                    rec = Alimento(id_r, nom_r, float(cant_r), uni_r, tipo_a)
                    refugio.recursos.agregar(rec.id_recurso, rec)
                    print("Recurso registrado.")
                else:
                    raise DatoInvalidoError("Subopción no válida.")
            elif opcion == "5":
                sub = input("(G)uardar o (C)argar JSON? [G/C]: ").strip().upper()
                if sub == "G":
                    refugio.guardar_json(archivo_json)
                    print(f"Guardado en '{archivo_json}'.")
                elif sub == "C":
                    refugio.cargar_json(archivo_json)
                    print(f"Cargado desde '{archivo_json}'.")
                else:
                    raise DatoInvalidoError("Opción no válida.")
            elif opcion == "6":
                demostrar_excepciones(refugio)
            elif opcion == "0":
                refugio.guardar_json(archivo_json)
                print("Cambios guardados en JSON. ¡Hasta luego!")
                break
            else:
                print("Opción no válida.")
        except (RefugioError, ValueError) as exc:
            print(f"[Error] {exc}")


if __name__ == "__main__":
    menu()