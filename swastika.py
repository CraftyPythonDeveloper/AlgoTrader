import os
import requests
import json
import urllib.parse
import webbrowser
import subprocess
from dotenv import load_dotenv
import websocket
import threading
from typing import Dict, Any, Optional, List
import time

from utils import load_valid_token, TOKEN_FILE
import csv
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

from concurrent.futures import ThreadPoolExecutor, as_completed
from sqlalchemy import create_engine, Column, Integer, String, Float
from sqlalchemy.orm import declarative_base, sessionmaker

load_dotenv()

Base = declarative_base()

class HistoricalData(Base):
    __tablename__ = os.getenv("HISTORY_TABLENAME", "history")
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    symbol = Column(String(50), nullable=False)
    time = Column(String(50))
    timestamp = Column(Integer, index=True)
    open = Column(Float)
    high = Column(Float)
    low = Column(Float)
    close = Column(Float)
    vwap = Column(Float)
    interval = Column(Integer)
    volume = Column(Integer)
    intoi = Column(Integer)
    oi = Column(Integer)

class SwastikaBroker:
    def __init__(self):
        self.api_url = os.getenv("ApiUrl", "https://partnerapi.swastika.co.in")
        self.redirect_url = os.getenv("RedirectUrl", "https://trade.swastika.co.in")
        
        self.x_api_key = os.getenv("XApiKey", "")
        # Assuming AccessKey refers to APIOwner / apikey as per standard configs
        self.api_owner = os.getenv("AccessKey", "")
        self.api_secret = os.getenv("AccessSecret", "")
        
        self.uid = None
        self.access_token = None
        self.suser_token = None
        self.ws = None
        
    def login(self):
        """
        Handles the complete login flow:
        1. Checks for active token in token.json
        2. If invalid, fetches AppSessionId
        3. Spawns the FastAPI callback server
        4. Opens default browser to authenticate
        5. Waits for callback to store the token and kills the server
        """
        token_data = load_valid_token()
        if token_data:
            print("Valid token found. Logged in successfully.")
            self.access_token = token_data.get("AccessToken")
            self.uid = token_data.get("Uid")
            self.suser_token = token_data.get("SuserToken")
            return
            
        print("No valid token found. Initiating OAuth flow...")
        session_id = self._get_app_session_id()
        if not session_id:
            raise Exception("Failed to get AppSessionId.")
        
        auth_url = f"{self.api_url.replace('api', '')}?AppSessionId={session_id}"
        # We assume the redirect domain might be the same as redirect_url minus specific paths
        # Actually the doc says: https://<swastika-domain>?AppSessionId=<sessionId>
        auth_url = f"{self.redirect_url}?AppSessionId={session_id}"
        
        print(f"Auth URL: {auth_url}")
        print(f"Starting local callback server on port 8000...")
        # Start FastAPI server in a subprocess
        # Using sys.executable to ensure same python environment
        import sys
        server_process = subprocess.Popen([sys.executable, "app.py"])
        
        # Give the server a second to start
        time.sleep(2)
        
        print(f"Opening browser for authentication: {auth_url}")
        webbrowser.open(auth_url)
        
        print("Waiting for authentication callback...")
        try:
            # Wait for the subprocess to finish (it shuts itself down after saving the token)
            server_process.wait(timeout=300) # 5 minutes timeout
        except subprocess.TimeoutExpired:
            print("Authentication timed out after 5 minutes.")
            server_process.terminate()
            raise Exception("Authentication timeout")
            
        # Re-check token now
        token_data = load_valid_token()
        if not token_data:
            raise Exception("Authentication finished but no valid token found in token.json.")
            
        print("Successfully authenticated via OAuth flow.")
        self.access_token = token_data.get("AccessToken")
        self.uid = token_data.get("Uid")
        self.suser_token = token_data.get("SuserToken")

    def _get_app_session_id(self) -> Optional[str]:
        """Fetches the session ID required for login redirection"""
        url = f"{self.api_url}/SignIn/GetAppSessionId"
        headers = {
            "Content-Type": "application/json",
            "X-API-Key": self.x_api_key,
            "APIOwner": self.api_owner
        }
        
        response = requests.post(url, headers=headers)
        if response.status_code == 200:
            data = response.json()
            if not data.get("IsError"):
                return data.get("Result", {}).get("Data", {}).get("AppSessionId")
        print(f"Error fetching session ID: {response.text}")
        return None

    def _get_auth_headers(self) -> Dict[str, str]:
        """Returns standard headers with JWT Bearer token"""
        if not self.access_token:
            raise Exception("User not authenticated. Please call login() first.")
        
        return {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.access_token}"
        }

    # ==========================
    # ORDER APIs
    # ==========================
    def place_order(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Places a new order"""
        url = f"{self.api_url}/PlaceOrders/PlaceOrder"
        # Ensure Uid is in payload
        if "Uid" not in payload and self.uid:
            payload["Uid"] = self.uid
            
        response = requests.post(url, headers=self._get_auth_headers(), json=payload)
        return response.json()

    def check_margin(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Checks margin before placing an order"""
        url = f"{self.api_url}/PlaceOrders/CheckMargin"
        if "Uid" not in payload and self.uid:
            payload["Uid"] = self.uid
        response = requests.post(url, headers=self._get_auth_headers(), json=payload)
        return response.json()

    def cancel_open_order(self, norenordno: str, **kwargs) -> Dict[str, Any]:
        """Cancels an open order"""
        url = f"{self.api_url}/PlaceOrders/CancelOpenOrders"
        payload = {"Uid": self.uid, "Norenordno": norenordno}
        payload.update(kwargs)
        response = requests.post(url, headers=self._get_auth_headers(), json=payload)
        return response.json()

    def modify_open_order(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Modifies an open order"""
        url = f"{self.api_url}/PlaceOrders/ModifyOpenOrders"
        if "Uid" not in payload and self.uid:
            payload["Uid"] = self.uid
        response = requests.post(url, headers=self._get_auth_headers(), json=payload)
        return response.json()

    def get_quotes(self, exch: str, token: str) -> Dict[str, Any]:
        """Gets quote information for a token"""
        url = f"{self.api_url}/PlaceOrders/GetQuotes"
        payload = {"Uid": self.uid, "Exch": exch, "Token": token}
        response = requests.post(url, headers=self._get_auth_headers(), json=payload)
        return response.json()

    def get_security_info(self, exch: str, token: str, is_linked_scrip: bool = False) -> Dict[str, Any]:
        """Gets script security info"""
        url = f"{self.api_url}/PlaceOrders/GetSecurityInfo"
        payload = {
            "Uid": self.uid, 
            "Exch": exch, 
            "Token": token,
            "IsLinkedScrip": is_linked_scrip
        }
        response = requests.post(url, headers=self._get_auth_headers(), json=payload)
        return response.json()

    def square_off_order(self, sq_off_req: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Squares off multiple regular orders"""
        url = f"{self.api_url}/PlaceOrders/SquareOffOrder"
        payload = {
            "Uid": self.uid,
            "SqOffOrderReq": sq_off_req
        }
        response = requests.post(url, headers=self._get_auth_headers(), json=payload)
        return response.json()

    # ==========================
    # BOOK & LIMIT APIs
    # ==========================
    def get_order_book(self, prd: str = "") -> Dict[str, Any]:
        """Gets the order book list"""
        url = f"{self.api_url}/OrderBook/GetOrderBookList"
        payload = {"Uid": self.uid, "prd": prd}
        response = requests.post(url, headers=self._get_auth_headers(), json=payload)
        return response.json()

    def exit_sno_order(self, norenordno: str, prd: str) -> Dict[str, Any]:
        """Exits an SNO (Cover/Bracket) order"""
        url = f"{self.api_url}/OrderBook/ExitSNO"
        payload = {
            "Uid": self.uid,
            "Norenordno": norenordno,
            "Prd": prd
        }
        response = requests.post(url, headers=self._get_auth_headers(), json=payload)
        return response.json()

    def get_position_book(self) -> Dict[str, Any]:
        """Gets position book list"""
        url = f"{self.api_url}/PositionBook/GetPositionBookList"
        payload = {"Uid": self.uid}
        response = requests.post(url, headers=self._get_auth_headers(), json=payload)
        return response.json()

    def position_conversion(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Converts position type"""
        url = f"{self.api_url}/PositionBook/PositionConversion"
        if "Uid" not in payload and self.uid:
            payload["Uid"] = self.uid
        response = requests.post(url, headers=self._get_auth_headers(), json=payload)
        return response.json()

    def get_trade_book(self) -> Dict[str, Any]:
        """Gets trade book list"""
        url = f"{self.api_url}/TradeBook/GetTradeBookList"
        payload = {"Uid": self.uid}
        response = requests.post(url, headers=self._get_auth_headers(), json=payload)
        return response.json()

    def get_holdings(self, prd: str) -> Dict[str, Any]:
        """Gets user holdings"""
        url = f"{self.api_url}/Holdings/GetHoldings"
        payload = {"Uid": self.uid, "Prd": prd}
        response = requests.post(url, headers=self._get_auth_headers(), json=payload)
        return response.json()

    def get_limits(self, prd: str = None, seg: str = None, exch: str = None) -> Dict[str, Any]:
        """Gets limits details for the logged-in user"""
        url = f"{self.api_url}/Limits/GetLimits"
        payload = {
            "Uid": self.uid,
            "Actid": self.uid,
            "Prd": prd,
            "Seg": seg,
            "Exch": exch
        }
        response = requests.post(url, headers=self._get_auth_headers(), json=payload)
        return response.json()

    # ==========================
    # HISTORICAL DATA APIs
    # ==========================
    def get_tp_series(self, exch: str = "NSE", token: str = "3045", start_time: Optional[int] = None, end_time: Optional[int] = None, intrv: str = "1") -> Dict[str, Any]:
        """
        Gets TP Series (Interval Data) from start to end time.
        
        Args:
            exch (str): Exchange name (e.g., "NSE"). Default: "NSE".
            token (str): Script Token (e.g., "3045"). Default: "3045".
            start_time (int, optional): Start time as Unix epoch seconds. Defaults to 24 hours ago.
            end_time (int, optional): End time as Unix epoch seconds. Defaults to current time.
            intrv (str): Candle size in minutes ("1", "3", "5", "15", "30", "60", "120", "240"). Default: "1".
            
        Example:
            broker.get_tp_series(exch="NSE", token="3045", start_time=1767183509, end_time=1767684629, intrv="1")
        """
        if end_time is None:
            end_time = int(time.time())
        if start_time is None:
            start_time = end_time - 86400  # Default to last 24 hours
            
        url = f"{self.api_url}/HistoricalData/TPSeries"
        payload = {
            "Uid": self.uid,
            "Exch": exch,
            "Token": token,
            "St": str(start_time),
            "Et": str(end_time),
            "Intrv": str(intrv)
        }
        response = requests.post(url, headers=self._get_auth_headers(), json=payload)
        if not response.ok or response.json()["Message"] == "Fail":
            print(f"*******************{response.json()}*********")
            raise AssertionError("Unable to get the data from historical data api")
        return response.json()

    def get_eod_data(self, sym: str = "NSE:SBIN-EQ", from_date: Optional[int] = None, to_date: Optional[int] = None) -> Dict[str, Any]:
        """
        Gets EOD (End of Day) data for a symbol.
        
        Args:
            sym (str): Symbol name (e.g., "NSE:RELIANCE-EQ"). Default: "NSE:SBIN-EQ".
            from_date (int, optional): From date (seconds since Jan 1 1970). Defaults to 30 days ago.
            to_date (int, optional): To date (seconds since Jan 1 1970). Defaults to current time.
            
        Example:
            broker.get_eod_data(sym="NSE:SBIN-EQ", from_date=1694131200, to_date=1730851200)
        """
        if to_date is None:
            to_date = int(time.time())
        if from_date is None:
            from_date = to_date - (30 * 86400)  # Default to last 30 days
            
        url = f"{self.api_url}/HistoricalData/EODData"
        payload = {
            "Uid": self.uid,
            "Sym": sym,
            "From": str(from_date),
            "To": str(to_date)
        }
        response = requests.post(url, headers=self._get_auth_headers(), json=payload)
        return response.json()

    # ==========================
    # WEBSOCKET ORDER FEED
    # ==========================
    def connect_order_feed(self, on_message_callback=None, on_error_callback=None, on_close_callback=None):
        """
        Connects to the order feed websocket via background thread.
        
        Args:
            on_message_callback (callable, optional): Triggers on incoming feed data. Takes 1 param (dict).
            on_error_callback (callable, optional): Triggers on connection error. Takes 1 param (Exception/str).
            on_close_callback (callable, optional): Triggers upon disconnection. Takes 2 params (close_status_code, close_msg).
            
        Example:
            def my_on_message(data):
                print(f"Update: {data}")
            
            broker.connect_order_feed(on_message_callback=my_on_message)
        """
        if not self.suser_token:
            raise Exception("User not fully authenticated for Feeds (SuserToken missing).")
            
        def on_open(ws):
            # Send connection payload
            connect_payload = {
                "t": "c",
                "apikey": self.api_owner,
                "apisecret": self.api_secret,
                "cid": self.uid,
                "source": "API"
            }
            ws.send(json.dumps(connect_payload))
            print("Order feed websocket connection request sent.")
            
        def on_message(ws, message):
            data = json.loads(message)
            
            # Automatically subscribe user after successful connection handshake
            if data.get("t") == "c" and data.get("s") == "ok":
                print("Order feed connected. Automatically subscribing user...")
                subscribe_payload = {
                    "t": "au",
                    "uid": self.uid,
                    "actid": self.uid,
                    "susertoken": self.suser_token,
                    "source": "API"
                }
                ws.send(json.dumps(subscribe_payload))
                
            if on_message_callback:
                on_message_callback(data)
                
        def on_error(ws, error):
            if on_error_callback:
                on_error_callback(error)
            else:
                print(f"Order Feed WS Error: {error}")
                
        def on_close(ws, close_status_code, close_msg):
            if on_close_callback:
                on_close_callback(close_status_code, close_msg)
            else:
                print("Order Feed WS Closed.")

        websocket.enableTrace(False)
        self.ws = websocket.WebSocketApp(
            "wss://mrkdata.swastika.co.in/OrderFeedWSServer",
            on_open=on_open,
            on_message=on_message,
            on_error=on_error,
            on_close=on_close
        )
        
        wst = threading.Thread(target=self.ws.run_forever)
        wst.daemon = True
        wst.start()
        return wst
        
    def disconnect_order_feed(self):
        """Closes the order feed websocket."""
        if self.ws:
            self.ws.close()
            self.ws = None

    # ==========================
    # HISTORICAL DB SYNC APIs
    # ==========================
    def validate_db_config(self):
        """
        Checks DB configuration credentials mapped inside .env, dynamically tests 
        connectivity using sqlalchemy matching the DB_DRIVER, and verifies that the history 
        tables structurally exist (automatically crafting them recursively if missing).
        
        Example:
            broker.validate_db_config()
        """
        host = os.getenv("DB_HOST")
        port = os.getenv("DB_PORT", "1433")
        username = os.getenv("DB_USERNAME")
        password = os.getenv("DB_PASSWORD")
        db_name = os.getenv("DATABASE_NAME")
        driver = os.getenv("DB_DRIVER", "ODBC Driver 17 for SQL Server")
        
        if not all([host, username, password, db_name]):
            raise ValueError("Database credentials missing from .env.")
            
        print(f"Validating database configuration. Driver: {driver}")
        encoded_password = urllib.parse.quote_plus(password)
        conn_str = f"mssql+pyodbc://{username}:{encoded_password}@{host}:{port}/{db_name}?driver={driver.replace(' ', '+')}"
        try:
            self._engine = create_engine(conn_str)
            Base.metadata.create_all(self._engine)
            logger.info("Database validation successful. Tables prepared.")
        except Exception as e:
            logger.error(f"Database connection failed: {e}")
            raise ConnectionError(f"Failed to connect to database or create tables: {str(e)}")

    def sync_historical_all(self, days: int, intrv: str = "1", symbol: Optional[str] = None, exch: str = "NSE"):
        """
        Orchestrates parallel historical data extraction for symbols from assets/NSE_symbols.txt
        and saves them actively into the SQL history table.
        
        Args:
            days (int): Number of days backwards to sync. (e.g., 3 queries last 72h window)
            intrv (str): Time interval. Default "1" minute.
            symbol (str, optional): Target specific mapping. Ex: "RELIANCE-EQ". Null sweeps all targets.
            exch (str): The exchange to filter logic. Ex: "NSE". Default "NSE".
            
        Example:
            # Sync 3 days of 5-minute candles exclusively for SBI:
            broker.sync_historical_all(days=3, intrv="5", symbol="SBIN-EQ")
        """
        if not hasattr(self, '_engine'):
            self.validate_db_config()
            
        concurrency = int(os.getenv("CONCURRENCY_LIMIT", "15"))
        symbol_map = []
        
        filepath = os.path.join(os.path.dirname(__file__), "assets", "NSE_symbols.txt")
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"Missing symbols file at {filepath}")
            
        with open(filepath, 'r') as f:
            reader = csv.DictReader(f)
            for row in reader:
                if row.get("Exchange") == exch:
                    if symbol and row.get("Symbol") != symbol:
                        continue
                    if row.get("Symbol") and row.get("Token"):
                        symbol_map.append((row.get("Symbol"), row.get("Token")))
        
        logger.info(f"Loaded {len(symbol_map)} symbols to sync from {exch}.")
        Session = sessionmaker(bind=self._engine)
        
        def fetch_and_insert(sym, tok):
            try:
                logger.info(f"Downloading historical data for symbol: {sym}")
                data_response = self.get_tp_series(
                    exch=exch, 
                    token=tok, 
                    start_time=int(time.time()) - (days * 86400), 
                    end_time=int(time.time()), 
                    intrv=intrv
                )
                
                if data_response.get("IsError") or not data_response.get("Result", {}).get("Data"):
                    return (sym, False, data_response.get("Message", "No complete data"))
                    
                records = data_response["Result"]["Data"]
                
                with Session() as session:
                    bulk_objs = []
                    for rec in records:
                        obj = HistoricalData(
                            symbol=sym,
                            time=rec.get("Time"),
                            timestamp=int(rec.get("Ssboe", 0)) if rec.get("Ssboe") else None,
                            open=float(rec.get("Into", 0)) if rec.get("Into") else 0.0,
                            high=float(rec.get("Inth", 0)) if rec.get("Inth") else 0.0,
                            low=float(rec.get("Intl", 0)) if rec.get("Intl") else 0.0,
                            close=float(rec.get("Intc", 0)) if rec.get("Intc") else 0.0,
                            vwap=float(rec.get("Intvwap", 0)) if rec.get("Intvwap") else 0.0,
                            interval=int(rec.get("Intv", 0)) if rec.get("Intv") else 0,
                            volume=int(rec.get("V", 0)) if rec.get("V") else 0,
                            intoi=int(rec.get("Intoi", 0)) if rec.get("Intoi") else 0,
                            oi=int(rec.get("Oi", 0)) if rec.get("Oi") else 0
                        )
                        bulk_objs.append(obj)
                    session.bulk_save_objects(bulk_objs)
                    session.commit()
                return (sym, True, len(bulk_objs))
            except Exception as e:
                return (sym, False, str(e))
                
        logger.info(f"Executing with concurrency limit: {concurrency} across {len(symbol_map)} symbols...")
        success_count, failure_count = 0, 0
        
        with ThreadPoolExecutor(max_workers=concurrency) as executor:
            future_to_sym = {executor.submit(fetch_and_insert, sym, tok): sym for sym, tok in symbol_map}
            for future in as_completed(future_to_sym):
                sym, completed, info = future.result()
                if completed:
                    success_count += 1
                else:
                    failure_count += 1
                    logger.warning(f"Failed to sync {sym}: {info}")
                    
        logger.info(f"Historical DB Sync Complete. Success: {success_count}, Failed: {failure_count}")

if __name__ == "__main__":
    # Test block
    broker = SwastikaBroker()
    print("Initiating Broker Login...")
    broker.login()
    print("Login sequence complete. Token obtained!")
