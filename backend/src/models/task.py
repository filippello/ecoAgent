# -*- coding: utf-8 -*-
"""
Modelos de datos para las tareas
"""
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime


class Location(BaseModel):
    """Ubicación geográfica"""
    latitude: float
    longitude: float
    address: Optional[str] = None


class WasteAnalysis(BaseModel):
    """Análisis de basura por foto individual"""
    photo_path: str
    location: Optional[Location] = Field(default=None, description="Ubicación GPS donde se tomó esta foto")
    area_sqm: float = Field(default=3.0, description="Área analizada en m² (por defecto 3m²)")
    waste_counts: Dict[str, int] = Field(
        description="Conteo por tipo: bolsas_plasticas, botellas, latas, papeles_carton, escombros, trapos, otros"
    )
    coverage_percentage: float = Field(
        ge=0, le=100, description="Porcentaje de cobertura de basura sobre piso visible"
    )
    volume_proxy: str = Field(description="Proxy de volumen: bajo/medio/alto")
    estimated_volume_m3: float = Field(description="Volumen estimado en metros cúbicos")
    area_division: Dict[str, float] = Field(
        description="División del área en 3 zonas con sus volúmenes respectivos"
    )
    risk_level: str = Field(
        default="bajo",
        description="Nivel de riesgo: bajo (basura común), medio (vidrios rotos), alto (biológico/punzocortante)"
    )


class TotalWasteEstimation(BaseModel):
    """Estimación total agregando análisis de todas las fotos"""
    total_photos: int
    total_area_analyzed_sqm: float
    total_volume_m3: float
    average_coverage_pct: float
    volume_breakdown_by_area: List[Dict[str, Any]]  # Permitir estructuras anidadas
    total_waste_counts: Dict[str, int]
    reasoning: str = Field(description="Resumen del análisis total")


class TaskEstimation(BaseModel):
    """Estimación de la tarea"""
    hours: float = Field(description="Cantidad de horas estimadas")
    people: int = Field(description="Cantidad de personas necesarias")
    confidence: float = Field(ge=0, le=1, description="Confianza de la estimación (0-1)")
    reasoning: str = Field(description="Razón de la estimación")


class PhotoQuote(BaseModel):
    """Cotización por foto individual"""
    photo_number: int
    volume_m3: float
    estimated_time_hours: float
    risk_level: str
    risk_factor: float
    adjusted_time_hours: float
    people: int = 1  # Siempre 1 persona por foto (3m²)
    labor_cost: float
    materials_cost: float
    materials_breakdown: Dict[str, Any] = Field(
        description="Desglose de materiales necesarios para esta foto específica"
    )
    subtotal: float


class DetailedPriceQuote(BaseModel):
    """Cotización profesional detallada"""
    # Cotizaciones por foto
    photo_quotes: List[PhotoQuote]

    # Totales
    total_people: int = Field(description="Total de personas (= cantidad de fotos)")
    total_time_hours: float = Field(description="Tiempo total (MAX de tiempos, trabajo paralelo)")
    total_labor_cost: float
    total_materials_cost: float
    total_price: float

    # Desglose formateado
    breakdown: str = Field(description="Desglose detallado en texto")


class PriceQuote(BaseModel):
    """Cotización de precio (legacy - mantener compatibilidad)"""
    estimated_hours: float
    people_count: int
    hourly_rate: float
    total_price: float
    breakdown: str = Field(description="Desglose del precio")


class Task(BaseModel):
    """Modelo de tarea del ecoagente"""
    task_id: str
    user_id: int
    description: str
    location: Location
    photo_urls: List[str] = Field(default_factory=list)

    # Análisis de basura (nuevo sistema)
    waste_analyses: Optional[List[WasteAnalysis]] = None
    total_waste_estimation: Optional[TotalWasteEstimation] = None

    # Estimación legacy (mantener por compatibilidad)
    estimation: Optional[TaskEstimation] = None
    quote: Optional[PriceQuote] = None

    status: str = Field(default="pending")  # pending, quoted, confirmed, rejected
    created_at: datetime = Field(default_factory=datetime.now)
    confirmed_at: Optional[datetime] = None


class CrowdfundingData(BaseModel):
    """Datos para presentación pública del crowdfunding"""
    general_description: str = Field(description="Descripción enriquecida para público general")
    detailed_description: str = Field(description="Descripción detallada del análisis (markdown)")
    geographic_location: str = Field(description="Ubicación legible (ej: 'Parque Centenario, CABA')")
    predominant_waste_types: List[str] = Field(description="Tipos de basura predominantes")
    risk_summary: str = Field(description="Resumen del nivel de riesgo")


class TaskSpecifics(BaseModel):
    """Datos técnicos específicos para coordinación y ejecución"""
    materials_needed: Dict[str, Any] = Field(description="Materiales necesarios con cantidades")
    estimated_time_hours: float = Field(description="Tiempo total estimado")
    people_required: int = Field(description="Cantidad de personas necesarias")
    labor_cost: float = Field(description="Costo de mano de obra")
    materials_cost: float = Field(description="Costo de materiales")
    photo_breakdown: List[Dict[str, Any]] = Field(description="Desglose por foto (PhotoQuote)")


class CrowdfundingPayload(BaseModel):
    """Payload completo para API externa (crowdfunding + coordinación)"""
    # Identificación
    task_id: str
    user_id: int

    # Datos de crowdfunding (públicos)
    crowdfunding_data: CrowdfundingData

    # Datos técnicos específicos (para coordinación)
    task_specifics: TaskSpecifics

    # Costo total del proyecto
    total_cost: float

    # Fotos y ubicación GPS
    photos: List[str] = Field(description="Paths/URLs de las fotos")
    location_gps: Location = Field(description="Ubicación GPS precisa")

    # Crowdfunding blockchain
    target_amount: float = Field(description="Monto objetivo del crowdfunding")
    receiver_address: str = Field(description="Dirección de wallet para recibir fondos")

    # Metadata
    created_at: datetime = Field(default_factory=datetime.now)


class ConfirmationResponse(BaseModel):
    """Respuesta de confirmación de API externa"""
    success: bool
    task_id: str
    message: str
    confirmation_code: Optional[str] = None
    tx_hash: Optional[str] = None
    contract_address: Optional[str] = None
