# EcoAgentCrow 🌱

Telegram bot for ecological waste cleanup task estimation and crowdfunding using AI and blockchain technology.

## Description

EcoAgentCrow is an intelligent Telegram bot that uses GPT-4 Vision to analyze photos of waste and debris, providing professional estimates for cleanup tasks and automatically deploying blockchain-based crowdfunding contracts to fund the cleanup efforts.

### Key Features

- 🤖 **AI-Powered Waste Analysis**: GPT-4 Vision analyzes photos to identify waste types, volume, and risk levels
- 💰 **Professional Pricing Engine**: Automated cost calculation based on waste volume, type, and risk factors
- 🔗 **Blockchain Integration**: Automatic smart contract deployment for crowdfunding campaigns
- ☁️ **Cloud Storage**: Supabase integration for photo storage and management
- 📊 **Detailed Reporting**: Professional breakdown of labor, materials, and time estimates
- 🌍 **GPS Location Tracking**: Precise geolocation for each cleanup area

## How It Works

1. **Photo Analysis**: User sends photos of waste/debris areas
2. **AI Inspection**: GPT-4 Vision analyzes each 3m² area for:
   - Waste types (plastic bags, bottles, debris, etc.)
   - Volume estimation (m³)
   - Risk level (low/medium/high)
   - Coverage percentage
3. **Professional Quote**: System calculates:
   - Labor costs per area
   - Materials needed
   - Number of people required
   - Total time estimate
4. **Crowdfunding Deployment**: Upon confirmation, deploys blockchain smart contract with:
   - Target funding amount
   - Task details and photos
   - Receiver wallet address
   - GPS location

## Architecture

```
ecoAgentCrow/
├── telegram-bot/
│   └── src/
│       ├── bot.py                    # Main application
│       ├── config.py                 # Configuration management
│       ├── handlers/
│       │   └── task_handler.py       # Conversation flow handler
│       ├── services/
│       │   ├── image_analysis.py     # GPT-4 Vision waste analysis
│       │   ├── pricing.py            # Professional pricing engine
│       │   ├── pricing_constants.py  # Pricing configuration
│       │   ├── storage_service.py    # Supabase Storage integration
│       │   ├── external_api.py       # Blockchain API integration
│       │   ├── waste_estimation.py   # Multi-photo aggregation
│       │   └── estimation.py         # LangChain estimation (legacy)
│       └── utils/
│           ├── logger.py             # Structured logging
│           └── llm_analysis_logger.py # LLM tracing
└── backend/
    └── src/
        └── models/
            └── task.py               # Pydantic data models
```

## Installation

### Requirements

- Python 3.10+
- Telegram Bot Token (from [@BotFather](https://t.me/botfather))
- OpenAI API Key (GPT-4 Vision access)
- Supabase Account (for photo storage)
- Next.js API endpoint (for blockchain integration)

### Setup

1. **Clone the repository**
```bash
git clone <repository-url>
cd ecoAgentCrow
```

2. **Create virtual environment**
```bash
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
```

3. **Install dependencies**
```bash
pip install -r requirements.txt
```

4. **Configure environment variables**
```bash
cp .env.example .env
```

Edit `.env` with your credentials:
```env
# Telegram Bot Configuration
TELEGRAM_BOT_TOKEN=your_telegram_bot_token

# OpenAI Configuration
OPENAI_API_KEY=your_openai_api_key

# Pricing Configuration (USD per hour)
HOURLY_RATE=50.0

# External API Configuration (Next.js blockchain API)
EXTERNAL_API_URL=http://localhost:3000/api/crowdfunding
EXTERNAL_API_KEY=your_api_key

# Crowdfunding / Blockchain
RECEIVER_WALLET_ADDRESS=0x...your_wallet_address

# Supabase Storage Configuration
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_ANON_KEY=your_anon_key
SUPABASE_SERVICE_ROLE_KEY=your_service_role_key
SUPABASE_BUCKET_NAME=irl-photos-bucket

# Logging
LOG_LEVEL=INFO
```

5. **Set up Supabase Storage**
   - Create a new Supabase project
   - Create a storage bucket named `irl-photos-bucket`
   - Set bucket to public or configure appropriate policies
   - Copy your project URL and service role key to `.env`

## Usage

### Starting the Bot

```bash
cd telegram-bot/src
python bot.py
```

### Bot Commands

- `/start` - Initialize the bot
- `/new_task` - Create a new cleanup task
- `/cancel` - Cancel current task creation

### Complete Workflow

1. **Start Task**: `/new_task`
2. **Describe Task**: Send a text description of the cleanup area
3. **Send Photos**: Send one or more photos of the waste areas
4. **Share Location**: Send GPS location for each photo
5. **Add More Photos**: Choose "Yes" to add more photos, or "No, continue" to proceed
6. **Review Quote**: Review the detailed professional quote
7. **Confirm**: Accept "Yes" or reject "No" the quote
8. **Contract Deployment**: Smart contract is deployed on blockchain

### Example Interaction

```
User: /new_task

Bot: Perfect! Let's create a new cleanup task.
     First, describe what needs to be done:

User: "Cleanup of plastic waste and debris in park area"

Bot: Great! Now send me photos of the area to clean up.
     I'll analyze each photo to estimate work required.
     📷 Send the first photo:

User: [sends photo]

Bot: 📍 Perfect! Now send me the GPS location for this photo.

User: [shares location]

Bot: ✅ Photo received and uploaded to cloud storage!

     Want to add another photo?
     • Yes - Add another area
     • No, continue - Proceed with analysis

User: No, continue

Bot: 🔍 Analyzing photos with AI...
     Please wait while I inspect the waste and calculate costs...

Bot: 📊 **DETAILED QUOTE**

     📸 **Photo 1** (3m²):
       • Volume: 0.45m³
       • Waste types: 15 plastic bags, 8 bottles, debris
       • Risk: Low 🟢 (×1.0)
       • Labor: $15.00
       • Materials: $3.60
       • Subtotal: $18.60

     👷 **Summary**
       • Total people: 1 person
       • Total time: 0.9 hours
       • Labor cost: $15.00
       • Materials cost: $3.60

     💰 **TOTAL: $19** (rounded for blockchain)

     Do you accept this quote?

User: Yes

Bot: ✅ Task confirmed successfully!

     Crowdfunding contract deployed:
     📝 Contract: 0xABCD...1234
     💳 Transaction: 0x9876...FEDC
     🎯 Target: $19

     Thank you! The cleanup task is now live for funding.
```

## Pricing System

### Pricing Model

The bot uses a sophisticated pricing engine that calculates costs based on:

1. **Volume Calculation**
   - Each photo represents 3m² area
   - AI estimates waste volume in cubic meters (m³)
   - Coverage percentage determines actual volume

2. **Waste Type Classification**
   - `bolsas_plasticas` (plastic bags): 0.3 hours/m³
   - `botellas` (bottles): 0.4 hours/m³
   - `latas` (cans): 0.4 hours/m³
   - `papeles_carton` (paper/cardboard): 0.3 hours/m³
   - `escombros` (debris): 0.8 hours/m³
   - `trapos` (rags/fabric): 0.5 hours/m³
   - `otros` (other): 0.5 hours/m³

3. **Risk Level Multipliers**
   - `bajo` (low): ×1.0 - Common trash
   - `medio` (medium): ×1.3 - Broken glass, sharp metals
   - `alto` (high): ×1.5 - Biological waste, hazardous materials

4. **Cost Components**
   - Labor: Base rate × hours × risk multiplier
   - Materials: $8.00 per m³ of waste
   - Total: Rounded to whole number for blockchain

### Configuration

Edit pricing in `telegram-bot/src/services/pricing_constants.py`:

```python
# Hourly rate per person (USD)
TARIFA_HORA_PERSONA = 50.0

# Standard times per waste type (hours per m³)
TIEMPO_POR_TIPO = {
    "bolsas_plasticas": 0.3,
    "botellas": 0.4,
    "latas": 0.4,
    # ...
}

# Risk multipliers
MULTIPLICADOR_RIESGO = {
    "bajo": 1.0,
    "medio": 1.3,
    "alto": 1.5
}
```

## AI Analysis

### GPT-4 Vision Analysis

For each photo, the AI inspector analyzes:

- **Area Division**: Breaks 3m² into manageable zones
- **Waste Identification**: Counts each waste type
- **Volume Estimation**: Calculates m³ of waste
- **Coverage Percentage**: % of area covered by waste
- **Risk Assessment**: Identifies hazardous materials
- **Reasoning**: Provides detailed justification

### Analysis Logging

All AI analyses are logged in `telegram-bot/src/logs/llm_analyses/` for:
- Debugging
- Quality assurance
- Model improvement
- Audit trails

## Blockchain Integration

### Smart Contract Deployment

Upon task confirmation, the bot:

1. Builds crowdfunding payload with:
   - Task description and photos
   - GPS location
   - Target funding amount
   - Receiver wallet address
   - Detailed breakdown

2. Sends to Next.js API (`EXTERNAL_API_URL`)

3. Receives response:
   - Transaction hash (`txHash`)
   - Contract address (`contractAddress`)

4. Stores confirmation for user

### API Integration

Expected Next.js API format:

**Request:**
```json
{
  "task_id": "uuid",
  "user_id": 12345,
  "crowdfunding_data": {
    "general_description": "...",
    "detailed_description": "...",
    "geographic_location": "Buenos Aires, Argentina",
    "predominant_waste_types": ["Plastic Bags", "Bottles"],
    "risk_summary": "Low Risk - Common trash..."
  },
  "task_specifics": {
    "materials_needed": {...},
    "estimated_time_hours": 0.9,
    "people_required": 1,
    "labor_cost": 15.00,
    "materials_cost": 3.60,
    "photo_breakdown": [...]
  },
  "total_cost": 19,
  "photos": ["https://supabase.co/storage/..."],
  "location_gps": {"latitude": -34.6, "longitude": -58.4},
  "target_amount": 19,
  "receiver_address": "0x...",
  "created_at": "2025-10-16T..."
}
```

**Response:**
```json
{
  "ok": true,
  "txHash": "0x9876...",
  "contractAddress": "0xABCD..."
}
```

## Supabase Storage

### Photo Storage Flow

1. User sends photo to Telegram
2. Bot downloads to local temp folder
3. Bot uploads to Supabase Storage in parallel with AI analysis
4. Public URL stored in task data
5. URL sent to blockchain API

### Storage Structure

```
irl-photos-bucket/
└── {task_id}/
    ├── 20251016_123456_photo_1.jpg
    ├── 20251016_123458_photo_2.jpg
    └── ...
```

### Retry Logic

- 3 automatic retries with exponential backoff
- Fallback to local path if upload fails
- Detailed error logging

## Data Models

### Task Model
```python
class Task(BaseModel):
    task_id: str
    user_id: int
    description: str
    photo_urls: List[str]
    waste_analyses: List[WasteAnalysis]
    created_at: datetime
```

### WasteAnalysis Model
```python
class WasteAnalysis(BaseModel):
    area_sqm: float = 3.0
    area_division: dict
    waste_counts: dict
    estimated_volume_m3: float
    coverage_percentage: float
    risk_level: str  # "bajo", "medio", "alto"
    reasoning: str
    location: Location
```

### DetailedPriceQuote Model
```python
class DetailedPriceQuote(BaseModel):
    photo_quotes: List[PhotoQuote]
    total_people: int
    total_time_hours: float
    total_labor_cost: float
    total_materials_cost: float
    total_price: float
    professional_breakdown: str
```

### CrowdfundingPayload Model
```python
class CrowdfundingPayload(BaseModel):
    task_id: str
    user_id: int
    crowdfunding_data: CrowdfundingData
    task_specifics: TaskSpecifics
    total_cost: float
    photos: List[str]
    location_gps: Location
    target_amount: float
    receiver_address: str
    created_at: datetime
```

## Logging

### Structured Logging

Uses `structlog` for JSON-formatted logs:

```python
logger.info(
    "task_created",
    task_id=task_id,
    user_id=user_id,
    photos_count=len(photos)
)
```

### LLM Analysis Logging

Separate logger for AI analyses:
- Raw LLM responses
- Parsed analyses
- Pricing calculations
- Stored in daily JSONL files

## Error Handling

### Timeout Configuration

- Bot network operations: 30 seconds
- OpenAI API calls: 60 seconds
- Blockchain deployment: 60 seconds
- Conversation timeout: 10 minutes

### Graceful Degradation

- Supabase upload fails → uses local path
- Analysis timeout → retry with increased timeout
- API error → returns user-friendly error message

## Development

### Running Tests

```bash
# Install dev dependencies
pip install pytest pytest-asyncio

# Run tests
pytest
```

### Code Structure

- **Modular Services**: Each service is independent and testable
- **Pydantic Models**: Strong typing and validation
- **Async/Await**: Non-blocking operations
- **Dependency Injection**: Easy to mock for testing

## Future Improvements

### Planned Features

- [ ] Database persistence (PostgreSQL)
- [ ] User authentication system
- [ ] Web dashboard for task monitoring
- [ ] Real-time cleanup progress updates
- [ ] Team assignment and routing
- [ ] Post-cleanup verification photos
- [ ] Rating and review system
- [ ] Analytics and reporting dashboard
- [ ] Multi-language support
- [ ] Mobile app integration

### Service Improvements

- **Image Analysis**: Train custom model for waste detection
- **Pricing**: Historical data-based pricing optimization
- **Storage**: CDN integration for faster photo loading
- **Blockchain**: Support multiple chains (Polygon, Arbitrum, etc.)

## Technologies

- **Bot Framework**: python-telegram-bot 20.7
- **AI/ML**: LangChain, OpenAI GPT-4 Vision
- **Storage**: Supabase Storage
- **Blockchain**: Ethereum smart contracts
- **Data Validation**: Pydantic 2.5
- **HTTP Client**: aiohttp 3.9
- **Logging**: structlog 24.1
- **Environment**: python-dotenv

## Security Notes

⚠️ **Important Security Practices:**

1. Never commit `.env` file to version control
2. Use environment variables for all secrets
3. Rotate API keys regularly
4. Use Supabase Service Role Key only in backend
5. Implement rate limiting for production
6. Validate all user inputs
7. Use HTTPS for all API communications

## Contributing

Contributions are welcome! Please:

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## License

MIT License - see LICENSE file for details

## Support

For questions, issues, or feature requests:
- Open an issue on GitHub
- Contact the development team

## Acknowledgments

- OpenAI for GPT-4 Vision API
- Telegram for Bot API
- Supabase for cloud storage
- LangChain community

---

Built with ❤️ for a cleaner planet 🌍
