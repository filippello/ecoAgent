# -*- coding: utf-8 -*-
"""
Constants for professional cost calculation
"""

# Standard times per waste type (hours per m³)
# Based on field experience with professional teams
TIME_PER_TYPE = {
    "bolsas_plasticas": 0.3,   # Lightweight, easy handling
    "botellas": 0.4,           # Requires separation and handling
    "latas": 0.3,              # Lightweight but may have sharp edges
    "papeles_carton": 0.2,     # Very light, quick to gather
    "escombros": 0.8,          # Heavy, requires more effort
    "trapos": 0.4,             # Bulky but lightweight
    "otros": 0.5               # Average time for unclassified waste
}

# Materials cost per cubic meter of waste
# Includes: industrial bags, gloves, basic equipment
MATERIALS_COST_PER_M3 = 8.0  # USD per m³

# Risk level multiplication factors
# Applied to work time to compensate for additional precautions
RISK_FACTORS = {
    "bajo": 1.0,      # Common waste (paper, cardboard, clean plastic)
    "medio": 1.3,     # Broken glass, sharp-edged cans
    "alto": 1.6       # Biological waste, sharps, chemicals
}

# Hourly rate per person (USD)
# Includes: salary, social charges, insurance
HOURLY_RATE_PER_PERSON = 50.0

# Minimum time per task (hours)
# Includes travel, setup and closing
MINIMUM_TIME = 0.5
