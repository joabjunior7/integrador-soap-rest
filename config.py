import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "dados" / "controle.db"
LOG_PATH = BASE_DIR / "logs" / "execucao.log"

SOAP_URL = os.getenv(
    "SOAP_URL",
    "http://webservices.oorsprong.org/websamples.countryinfo/CountryInfoService.wso",
)
REST_URL = os.getenv(
    "REST_URL",
    "https://jsonplaceholder.typicode.com/posts",
)

TIMEOUT_SEGUNDOS = int(os.getenv("TIMEOUT_SEGUNDOS", "15"))
MAX_TENTATIVAS = int(os.getenv("MAX_TENTATIVAS", "3"))
