# Integration Guide – Redirect Handling (OAuth Flow)

This document provides technical guidance for integrating with our platform through a
secure OAuth flow. It outlines the onboarding process, session initiation, user login
redirection, encrypted response handling, and important security considerations.

---

## 1. Onboarding Process

### 1.1 Registration and Agreement

Client must register with our platform by submitting:

- Organization legal name and primary technical contact details
- Return URL for post-authentication redirection (HTTPS only)
- Whitelisted IP addresses for server-to-server (S2S) API access

> A contractual agreement must be signed to proceed with integration.

### 1.2 Credential Issuance

Upon approval, we will provision the following unique credentials:

| Credential | Description |
|------------|-------------|
| **API Owner** | Unique identifier for your application (`APIOwner`) |
| **API Key** | Unique identifier for S2S API calling (`X-API-Key`) |
| **AES Key** | Symmetric key for decrypting response payloads |

> ⚠️ All sensitive credentials must be stored securely in your backend infrastructure.

---

## 2. Session Initialization and Login Flow

### 2.1 Obtaining a Session ID

Once the client has received credentials, they must initiate an OAuth login session using
the following API call.

#### Endpoint

```http
POST /SignIn/GetAppSessionId
```

#### Authentication

- **Required:** S2S-based authentication (IP Whitelist)

#### Headers

| Header | Value |
|--------|-------|
| `Content-Type` | `application/json` |
| `X-API-Key` | your api key |
| `APIOwner` | your owner key |

#### Request

No request body is required.

#### Response

```json
{
  "StatusCode": 200,
  "Message": "Request successful.",
  "IsError": false,
  "ResponseException": null,
  "Result": {
    "ResponseId": 1,
    "ResponseMessage": "Session id successfully generated",
    "Data": {
      "AppSessionId": "56C7C226-8000-483B-84E7-E7BC3F31024C"
    }
  }
}
```

> **Note:** The session ID is a time-bound, single-use token that identifies the login session.

#### Error Codes

| Code | Message | Description |
|------|---------|-------------|
| `400` | Bad Request | Missing or invalid input |
| `401` | Unauthorized | Invalid session |
| `404` | Not Found | User not found |
| `500` | Internal Error | Server error |
| `429` | Too Many Requests | API Rate limits |

---

### 2.2 Redirecting to the Login Subdomain

Once the client obtains the Session ID (through a server-to-server API call), the customer
will be redirected to the Swastika login URL to complete the login process.

#### Redirect URL Format

```
https://<swastika-domain>?AppSessionId=<sessionId>
```

This initiates the login flow for the end-user on a secure interface.

---

## 3. Customer Authentication and Callback

### 3.1 End-User Login

- The customer will authenticate using the interface hosted on the subdomain.
- Upon successful login, the system will generate a response payload encrypted with
  the client's AES key.

### 3.2 Callback to Client's Return URL

After login, the system redirects the user to the registered return URL, appending the
encrypted payload as a query parameter.

#### Example Return URL

```
https://client-domain.com/ApiName?ReturnParameter=<Encrypted Value>
```

The payload parameter contains encrypted information such as user identity and session details.

#### Encrypted Value Example

```
U2FsdGVkX18L/jvKzSDY9b6qo0EyDkaX1tYrukhaZtPPpxk3yyJx2EEyu9oWyxV+E5i3r1emx
UC0VhNuDPSx2vcbdunKPjXP61XgeqbRIABu/8eG0NnZRYOZO65Xqn85zblCE9VXkHd7hZM
QhYV5AHWCReVDN3gBV8DdK9apT68J2H7UtYlCLzQBTOred1rYfvz5blvuoVSjRVOzjqJ0fmw
7jaEnRceB9SQ0fGNnGxwDpQ5YyKCq8Pw+Vq/b0DDeFNnL6PfVRiuMn2g6KqW2/5A4BaS0
p/DoyOyHmQoiUpoXQgFnAE/sP6YyffyAztm8sZGSrohqTuuan+OJxjEqUIeD0GzEwwMANAP
gFwgV0cPbHbWp6MBrJGYq2M6/MONcHcVxjUzx27o9Rdpv74DX2JRS+E8BDjnfX4fiUsD8iF
bQpTXPPYs1tVnZ6Kl5uDtJFvyXCAMT3e6HcdHb2MIv6TBoNlAon4ksEUTr9Bx3dQssLLAb
aot48Wdh2jl5vUMfnPcgt2ZwxQf9KdsFuAq6AsBOIY/E9t9/r8altvAL2Gtrtr43aEU5Pam3h
Gg6KsbM+ZKbLMbkA5Y2y657FFSy/fMvLxDaTnsKg7YCE5uvu2qHM9LxHfFrtd02MYvbDsgU
aP+KnsVhEYrz85BY3xPSEdJ2vzewcSXyncf+q3dW16gso48EQsr5arfFSkU0cUdXoPYk3FF6
2edz88ec8ZvXhiFZzwBzQbJ3sdnt0KxUeSiLlwD7ynOwrB7W7aVFr4iWII1J/EZWC0vW4Pv
os3wPzIT6qXc7f5aTiDx2HfxbQOwgKU/KZWWT+GWYiZlKR4f/dd/aNMegG2VLoc5Nn
```

---

## 4. Decrypting the Encrypted Payload

The client's backend must handle the payload parameter and decrypt it using the AES key
provided during onboarding.

### 4.1 Decryption Requirements

We are using **AES Everywhere** to encrypt and decrypt data. Below are the details:

#### Encryption Library

| System | Library | Mode |
|--------|---------|------|
| **Older systems** | [aes-everywhere-legacy](https://github.com/mervick/aes-everywhere-legacy) | AES/256/CBC/PKCS7 |
| **New systems** | [aes-bridge](https://github.com/mervick/aes-bridge) | Legacy Mode / Compatibility |

> **NOTE**
> - Use the valid AES key provided to you during the registration process by Swastika.
> - We are using AES Everywhere - older systems (AES/256/CBC/PKCS7). For new systems use "Legacy Mode / Compatibility" to encrypt and decrypt data.
> - The decrypted payload contains login response data that allows the client's system to determine the authentication result and continue with the next process.

#### Decrypted Response Format (example)

```json
{
  "Uid": "C12345",
  "AccessToken": "Access token of client",
  "AccessTokenExpiry": "2025-11-09T16:04:04.9527223Z",
  "Name": "Client Name",
  "SuserToken": "User token for feed"
}
```

| Field | Type | Description |
|-------|------|-------------|
| `Uid` | `string` | Unique client identifier |
| `AccessToken` | `string` | Bearer token for API calls |
| `AccessTokenExpiry` | `string` | ISO 8601 expiry timestamp |
| `Name` | `string` | Client name *(Optional)* |
| `SuserToken` | `string` | User token for feed *(Optional)* |

---


# 1. GENERAL INSTRUCTIONS

## 1.1 REST REQUEST PARAMETERS

Each REST call will have the below compulsory request parameter in the header:

**Bearer JWT** — Authorization header using the Bearer scheme
*(Example: `Bearer 12345abcdef`)*

| Property | Value        |
|----------|--------------|
| Name     | Authorization |
| In       | header       |

> **NOTE:**
> - IP whitelisting is compulsory.
> - All APIs are considered as `POST` method.
> - All input as well as output data types will be JSON formatted.

---

## 1.2 REST RESPONSE PARAMETERS

The response comes as a JSON object. Parameters within the JSON object will be in **String format**.

The following parameters are returned in every response:

| Parameter          | Type     |
|--------------------|----------|
| StatusCode         | `int`    |
| Message            | `string` |
| IsError            | `bool`   |
| ResponseException  | `object` |
| Result             | `object` |

---

### SAMPLE RESPONSES

#### ✅ When Success

```json
{
  "StatusCode": 200,
  "Message": "Request successful.",
  "IsError": false,
  "ResponseException": null,
  "Result": {
    "Data": {
      "ResponseId": 1,
      "ResponseMessage": "Request successful."
    }
  }
}
```

#### ❌ When Error

```json
{
  "StatusCode": 401,
  "Message": "Fail",
  "IsError": true,
  "ResponseException": {
    "ExceptionMessage": "Invalid Key or Secret",
    "Details": null,
    "ValidationErrors": null
  },
  "Result": null
}
```

#### ⚠️ When Validate

```json
{
  "StatusCode": 400,
  "Message": "Fail",
  "IsError": true,
  "ResponseException": {
    "ExceptionMessage": "Request responded with validation error(s). Please correct the specified validation errors and try again.",
    "Details": null,
    "ValidationErrors": [
      {
        "Field": "Name",
        "Message": "Name is required."
      },
      {
        "Field": "Mobile",
        "Message": "Mobile is required."
      }
    ]
  },
  "Result": null
}
```

---


# 2. PLACE ORDERS

## 2.1 PLACE ORDER

### DESCRIPTION
Allow to place new order.

### URL
```
<protocol>://<BaseUrl>/PlaceOrders/PlaceOrder
```

### INPUT

| S.No. | Parameter       | Description                                                                                                                          | Mandatory/Comments |
|-------|-----------------|--------------------------------------------------------------------------------------------------------------------------------------|--------------------|
| 1     | Uid             | User id of the logged in user / Client Code                                                                                          | Yes                |
| 2     | Exch            | Exchange (Select from `exarr` Array)                                                                                                 | Yes                |
| 3     | Tsym            | Unique id of contract on which order to be placed. (use url encoding to avoid special char error for symbols like M&M)               | Yes                |
| 4     | Qty             | Order Quantity                                                                                                                       | Yes                |
| 5     | Prc             | Order Price                                                                                                                          | Yes                |
| 6     | Trgprc          | Only to be sent in case of SL-LMT / SL-MKT order.                                                                                   | No                 |
| 7     | Dscqty          | Disclosed quantity (Max 10% for NSE, and 50% for MCX)                                                                               | No                 |
| 8     | Prd             | Product name (Select from `prarr` Array)                                                                                             | Yes                |
| 9     | Trantype        | Transaction type (`B` → BUY, `S` → SELL)                                                                                            | Yes                |
| 10    | Prctyp          | Price type — `LMT` / `SL-LMT`                                                                                                       | Yes                |
| 11    | Mkt_Protection  | Market order protection percentage. Applicable only for MKT orders in BSE/BFO/BCS and MCX segments.                                 | No                 |
| 12    | Ret             | Retention type (Show options as per allowed exchanges)                                                                               | Yes                |
| 13    | Remarks         | Any tag by user to mark order.                                                                                                       | No                 |
| 14    | OrderSource     | Used to generate exchange info fields.                                                                                               | No                 |
| 15    | Bpprc           | Book Profit Price applicable only if product is selected as `B` (Bracket order)                                                      | No                 |
| 16    | Blprc           | Book loss Price applicable only if product is selected as `H` and `B` (High Leverage and Bracket order)                              | No                 |
| 17    | Trailprc        | Trailing Price applicable only if product is selected as `H` and `B` (High Leverage and Bracket order)                              | No                 |
| 18    | Amo             | `Yes`, if not sent or not `"Yes"`, will be treated as Regular order.                                                                 | No                 |
| 19    | Algo_id         | Exchange approved algo id                                                                                                            | No                 |
| 20    | Naic_code       | Naic code                                                                                                                            | No                 |
| 21    | App_inst_id     | App Install Id                                                                                                                       | No                 |
| 22    | Ipaddr          | Global IP of internet access                                                                                                         | No                 |

### SAMPLE REQUEST

```json
{
  "Uid": "DEMO",
  "Exch": "NSE",
  "Tsym": "ACC-EQ",
  "Qty": "1",
  "Prc": "2224.6",
  "Trgprc": "2224.6",
  "Dscqty": "0",
  "Prd": "I",
  "Trantype": "B",
  "Prctyp": "SL-LMT",
  "Mkt_Protection": null,
  "Ret": "DAY",
  "Remarks": null,
  "OrderSource": "MOB",
  "Bpprc": null,
  "Blprc": null,
  "Amo": "No",
  "Tsym2": null,
  "Trantype2": null,
  "Qty2": null,
  "Prc2": null,
  "Tsym3": null,
  "Trantype3": null,
  "Qty3": null,
  "Prc3": null
}
```

### RESPONSE

| S.No. | Parameter       | Description                                      |
|-------|-----------------|--------------------------------------------------|
| 1     | ResponseId      | Response Id                                      |
| 2     | ResponseMessage | Response Message                                 |
| 3     | Data            | Object of Place Order Response (see DATA table)  |

### DATA

| S.No. | Parameter    | Description    |
|-------|--------------|----------------|
| 1     | Stat         | `Ok` / `Not_Ok` |
| 2     | Request_time | Request time   |
| 3     | NorenOrdNo   | Order Number   |
| 4     | Emsg         | Error Message  |

### SAMPLE RESPONSE

```json
{
  "StatusCode": 200,
  "Message": "Request successful.",
  "IsError": false,
  "ResponseException": null,
  "Result": {
    "ResponseId": 1,
    "ResponseMessage": "Order placed successfully",
    "Data": {
      "Stat": "Ok",
      "Request_time": "18:57:44 27-11-2025",
      "NorenOrdNo": "25111700000075",
      "Emsg": null
    }
  }
}
```

---

## 2.2 CHECK MARGIN

### DESCRIPTION
Allow to check margin for place order.

### URL
```
<protocol>://<BaseUrl>/PlaceOrders/CheckMargin
```

### INPUT

| S.No. | Parameter   | Description                                                                                                     | Mandatory/Comments |
|-------|-------------|-----------------------------------------------------------------------------------------------------------------|--------------------|
| 1     | Uid         | Logged in User Id / Client Code                                                                                 | Yes                |
| 2     | Exch        | Exchange (Select from `exarr` Array). Possible values: `NSE`, `NFO`, `MCX`, `NCX`, `CDS`, `BCD`, `BFO`, `BSE`, `NCOM` | Yes          |
| 3     | Tsym        | Unique id of contract on which order to be placed. (use url encoding to avoid special char error for symbols like M&M) | Yes           |
| 4     | Qty         | Order Quantity                                                                                                  | Yes                |
| 5     | Prc         | Order Price                                                                                                     | Yes                |
| 6     | Trgprc      | Only to be sent in case of SL-LMT / SL-MKT order                                                               | No                 |
| 7     | Prd         | Product name (Select from `prarr` Array). Possible values: `I` (INTRADAY), `C` (DELIVERY CASH), `M` (DELIVERY F&O), `B` (BRACKET ORDER), `H` (COVER ORDER) | Yes |
| 8     | Trantype    | Transaction type (`B` → BUY, `S` → SELL)                                                                       | Yes                |
| 9     | Prctyp      | Price type — `LMT` / `MKT` / `SL-LMT` / `SL-MKT`                                                              | Yes                |
| 10    | Blprc       | Book loss Price applicable only if product is selected as `H` and `B` (High Leverage and Bracket order)         | No                 |
| 11    | Rorgqty     | Optional field. Applicable only for modify order — open order quantity                                          | No                 |
| 12    | Fillshares  | Optional field. Applicable only for modify order — quantity already filled                                      | No                 |
| 13    | Rorgprc     | Optional field. Applicable only for modify order — open order price                                             | No                 |
| 14    | Orgtrgprc   | Optional field. Applicable only for modify order — open order trigger price                                     | No                 |
| 15    | Norenordno  | Optional field. Applicable only for `H` or `B` order modification                                              | No                 |
| 16    | Snonum      | Optional field. Applicable only for `H` or `B` order modification                                              | No                 |

### SAMPLE REQUEST

```json
{
  "Uid": "DEMO",
  "Exch": "NSE",
  "Tsym": "ACC-EQ",
  "Qty": "1",
  "Prc": "2224.6",
  "Trgprc": "2224.6",
  "Prd": "I",
  "Trantype": "B",
  "Prctyp": "SL-LMT",
  "Blprc": null,
  "Rorgqty": null,
  "Fillshares": null,
  "Rorgprc": null,
  "Orgtrgprc": null,
  "Norenordno": null,
  "Snonum": null
}
```

### RESPONSE

| S.No. | Parameter       | Description                                     |
|-------|-----------------|-------------------------------------------------|
| 1     | ResponseId      | Response Id                                     |
| 2     | ResponseMessage | Response Message                                |
| 3     | Data            | Object of Place Order Response (see DATA table) |

### DATA

| S.No. | Parameter      | Description                                                        |
|-------|----------------|--------------------------------------------------------------------|
| 1     | Stat           | `Ok` / `Not_Ok` (Success or failure indication)                    |
| 2     | Request_time   | Response received time                                             |
| 3     | Remarks        | This field will be available only on success                       |
| 4     | Cash           | Total credits available for order                                  |
| 5     | Marginused     | Total margin used                                                  |
| 6     | Marginusedprev | Margin used prev                                                   |
| 7     | Ordermargin    | Order margin                                                       |
| 8     | Emsg           | This will be present only if Order placement fails                 |

### SAMPLE RESPONSE

```json
{
  "StatusCode": 200,
  "Message": "Request successful.",
  "IsError": false,
  "ResponseException": null,
  "Result": {
    "ResponseId": 1,
    "ResponseMessage": null,
    "Data": {
      "Stat": "Ok",
      "Request_time": "11:35:36 12-11-2025",
      "Remarks": "Insufficient Balance",
      "Cash": "0.00",
      "Marginused": "1941.00",
      "Marginusedprev": "0.00",
      "Ordermargin": "1941.00",
      "Emsg": null
    }
  }
}
```

## 2.3 CANCEL OPEN ORDERS

### DESCRIPTION
Allow to cancel open orders.

### URL
```
<protocol>://<BaseUrl>/PlaceOrders/CancelOpenOrders
```

### INPUT

| S.No. | Parameter    | Description                  | Mandatory/Comments |
|-------|--------------|------------------------------|--------------------|
| 1     | Uid          | User Id/Client Code          | Yes                |
| 2     | Norenordno   | Order Number                 | Yes                |
| 3     | App_inst_id  | App Install Id               | No                 |
| 4     | Ipaddr       | Global IP of internet access | No                 |

### SAMPLE REQUEST

```json
{
  "Uid": "DEMO",
  "Norenordno": "22072700000036",
  "App_inst_id": "95FD40A3-8395-45D0-86A3-5B1A3B783CB1",
  "Ipaddr": "192.168.9.11"
}
```

### RESPONSE

| S.No. | Parameter       | Description                                  |
|-------|-----------------|----------------------------------------------|
| 1     | ResponseId      | Response Id                                  |
| 2     | ResponseMessage | Response Message                             |
| 3     | Data            | Object of Response (see DATA table)          |

### DATA

| S.No. | Parameter    | Description                                                    |
|-------|--------------|----------------------------------------------------------------|
| 1     | Stat         | `Ok` / `Not_Ok` (Success or failure indication)                |
| 2     | Request_time | Response received time                                         |
| 3     | result       | Noren Order number of the cancelled order                      |
| 4     | Emsg         | This will be present only if Order cancellation fails          |

### SAMPLE RESPONSE

```json
{
  "StatusCode": 200,
  "Message": "Request successful.",
  "IsError": false,
  "ResponseException": null,
  "Result": {
    "ResponseId": 1,
    "ResponseMessage": null,
    "Data": {
      "Stat": "Ok",
      "Request_time": "12:50:17 27-11-2025",
      "result": "22072700000026",
      "Emsg": null
    }
  }
}
```

---

## 2.4 MODIFY OPEN ORDERS

### DESCRIPTION
Allow to modify open orders.

### URL
```
<protocol>://<BaseUrl>/PlaceOrders/ModifyOpenOrders
```

### INPUT

| S.No. | Parameter       | Description                                                                                                                                         | Mandatory/Comments |
|-------|-----------------|-----------------------------------------------------------------------------------------------------------------------------------------------------|--------------------|
| 1     | Uid             | User id of the logged in user / Client Code                                                                                                         | Yes                |
| 2     | Exch            | Exchange                                                                                                                                            | Yes                |
| 3     | norenordno      | Order number which needs to be modified                                                                                                             | Yes                |
| 4     | Prctyp          | This can be modified                                                                                                                                | No                 |
| 5     | Prc             | New price (Modified)                                                                                                                                | No                 |
| 6     | Qty             | New Quantity (Modified — please do not send only the pending qty in this field)                                                                     | No                 |
| 7     | Tsym            | Unique id of contract on which order was placed. Can't be modified, must be the same as the original order (use url encoding to avoid special char error for symbols like M&M) | Yes |
| 8     | Ret             | New Retention type of the order                                                                                                                     | No                 |
| 9     | Mkt_Protection  | Market order protection percentage. Applicable only for MKT orders in BSE/BFO/BCS and MCX segments.                                                | No                 |
| 10    | Trgprc          | New trigger price in case of SL-MKT or SL-LMT                                                                                                      | No                 |
| 11    | bpprc           | Book Profit Price applicable only if product is selected as `B` (Bracket order)                                                                     | No                 |
| 12    | blprc           | Book loss Price applicable only if product is selected as `H` and `B` (High Leverage and Bracket order)                                             | No                 |
| 13    | trailprc        | Trailing Price applicable only if product is selected as `H` and `B` (High Leverage and Bracket order)                                              | No                 |
| 14    | Dscqty          | Disclosed Quantity                                                                                                                                  | No                 |
| 15    | OrderSource     | Used to generate exchange info fields                                                                                                               | No                 |
| 16    | App_inst_id     | App Install Id                                                                                                                                      | No                 |
| 17    | Ipaddr          | Global IP of internet access                                                                                                                        | No                 |

### SAMPLE REQUEST

```json
{
  "Uid": "DEMO",
  "Exch": "NSE",
  "norenordno": "22072800000041",
  "Prctyp": "LMT",
  "Prc": "1300",
  "Qty": "1",
  "Tsym": "DRREDDY-EQ",
  "Ret": "DAY",
  "Mkt_Protection": null,
  "Trgprc": null,
  "bpprc": null,
  "blprc": null,
  "trailprc": null,
  "Dscqty": "0",
  "OrderSource": "API",
  "App_inst_id": "95FC40A4-8295-45D1-85A2-5B1A5B383CB5",
  "Ipaddr": "192.168.19.71"
}
```

### RESPONSE

| S.No. | Parameter       | Description                         |
|-------|-----------------|-------------------------------------|
| 1     | ResponseId      | Response Id                         |
| 2     | ResponseMessage | Response Message                    |
| 3     | Data            | Object of Response (see DATA table) |

### DATA

| S.No. | Parameter    | Description                                                        |
|-------|--------------|--------------------------------------------------------------------|
| 1     | Stat         | `Ok` / `Not_Ok` (Modify order success or failure indication)       |
| 2     | Request_time | Response received time                                             |
| 3     | result       | Order number of the order modified                                 |
| 4     | Emsg         | This will be present only if Order modification fails              |

### SAMPLE RESPONSE

```json
{
  "StatusCode": 200,
  "Message": "Request successful.",
  "IsError": false,
  "ResponseException": null,
  "Result": {
    "ResponseId": 1,
    "ResponseMessage": null,
    "Data": {
      "Stat": "Ok",
      "Request_time": "14:18:52 27-11-2025",
      "result": "25111700000022",
      "Emsg": null
    }
  }
}
```

---

## 2.5 GET QUOTES

### DESCRIPTION
Allow to get quotes information.

### URL
```
<protocol>://BaseUrl/PlaceOrders/GetQuotes
```

### INPUT

| S.No. | Parameter | Description         | Mandatory/Comments |
|-------|-----------|---------------------|--------------------|
| 1     | Uid       | User Id/Client Code | Yes                |
| 2     | Exch      | Exchange            | Yes                |
| 3     | Token     | Scrip Token         | Yes                |

### SAMPLE REQUEST

```json
{
  "Uid": "DEMO",
  "Exch": "NSE",
  "Token": "25"
}
```

### RESPONSE

| S.No. | Parameter       | Description                         |
|-------|-----------------|-------------------------------------|
| 1     | ResponseId      | Response Id                         |
| 2     | ResponseMessage | Response Message                    |
| 3     | Data            | Object of Response (see DATA table) |

### DATA

| S.No. | Parameter  | Description                                                    |
|-------|------------|----------------------------------------------------------------|
| 1     | Stat       | `Ok` / `Not_Ok` — Success or failure indication                |
| 2     | Request_time | Request time — present only in a successful response         |
| 3     | Exch       | Exchange                                                       |
| 4     | Tsym       | Trading Symbol                                                 |
| 5     | Cname      | Company Name                                                   |
| 6     | Symname    | Symbol Name                                                    |
| 7     | Seg        | Segment                                                        |
| 8     | Instname   | Instrument Name                                                |
| 9     | Isin       | ISIN                                                           |
| 10    | Pp         | Price precision                                                |
| 11    | Ls         | Lot Size                                                       |
| 12    | Ti         | Tick Size                                                      |
| 13    | Mult       | Multiplier                                                     |
| 14    | Uc         | Upper circuit limit                                            |
| 15    | Lc         | Lower circuit limit                                            |
| 16    | Prcftr_d   | Price factor `((GN / GD) * (PN/PD))`                          |
| 17    | token      | Token                                                          |
| 18    | lp         | LTP                                                            |
| 19    | O          | Open Price                                                     |
| 20    | H          | Day High Price                                                 |
| 21    | L          | Day Low Price                                                  |
| 22    | V          | Volume                                                         |
| 23    | Ltq        | Last trade quantity                                            |
| 24    | Ltt        | Last trade time                                                |
| 25    | Bp1        | Best Buy Price 1                                               |
| 26    | Sp1        | Best Sell Price 1                                              |
| 27    | Bp2        | Best Buy Price 2                                               |
| 28    | Sp2        | Best Sell Price 2                                              |
| 29    | Bp3        | Best Buy Price 3                                               |
| 30    | Sp3        | Best Sell Price 3                                              |
| 31    | Bp4        | Best Buy Price 4                                               |
| 32    | Sp4        | Best Sell Price 4                                              |
| 33    | Bp5        | Best Buy Price 5                                               |
| 34    | Sp5        | Best Sell Price 5                                              |
| 35    | Bq1        | Best Buy Quantity 1                                            |
| 36    | Sq1        | Best Sell Quantity 1                                           |
| 37    | Bq2        | Best Buy Quantity 2                                            |
| 38    | Sq2        | Best Sell Quantity 2                                           |
| 39    | Bq3        | Best Buy Quantity 3                                            |
| 40    | Sq3        | Best Sell Quantity 3                                           |
| 41    | Bq4        | Best Buy Quantity 4                                            |
| 42    | Sq4        | Best Sell Quantity 4                                           |
| 43    | Bq5        | Best Buy Quantity 5                                            |
| 44    | Sq5        | Best Sell Quantity 5                                           |
| 45    | Bo1        | Best Buy Orders 1                                              |
| 46    | So1        | Best Sell Orders 1                                             |
| 47    | Bo2        | Best Buy Orders 2                                              |
| 48    | So2        | Best Sell Orders 2                                             |
| 49    | Bo3        | Best Buy Orders 3                                              |
| 50    | So3        | Best Sell Orders 3                                             |
| 51    | Bo4        | Best Buy Orders 4                                              |
| 52    | So4        | Best Sell Orders 4                                             |
| 53    | Bo5        | Best Buy Orders 5                                              |
| 54    | So5        | Best Sell Orders 5                                             |
| 55    | Emsg       | Error messages                                                 |
| 56    | Lut        | Last updated time                                              |
| 57    | Toi        | Total open interest for underlying                             |
| 58    | C          | Close Price                                                    |
| 59    | Ap         | Average trade price                                            |
| 60    | Tbq        | Total buy qty                                                  |
| 61    | Tsq        | Total sell qty                                                 |

### SAMPLE RESPONSE

```json
{
  "StatusCode": 200,
  "Message": "Request successful.",
  "IsError": false,
  "ResponseException": null,
  "Result": {
    "ResponseId": 1,
    "ResponseMessage": "Executed successfully",
    "Data": {
      "Stat": "Ok",
      "Request_time": "18:15:17 12-11-2025",
      "Exch": "NSE",
      "Tsym": "ADANIENT-EQ",
      "Cname": "ADANI ENTERPRISES LIMITED",
      "Symname": "ADANIENT",
      "Seg": "EQT",
      "Instname": "EQ",
      "Isin": "INE423A01024",
      "Pp": "2",
      "Ls": "1",
      "Ti": "0.10",
      "Mult": "1",
      "Uc": "2603.40",
      "Lc": "2130.20",
      "Prcftr_d": "(1 / 1 ) * (1 / 1)",
      "token": "25",
      "lp": "2500.00",
      "O": "2400.00",
      "H": "2500.00",
      "L": "2399.00",
      "V": "16",
      "Ltq": "1",
      "Ltt": "12:27:52",
      "Bp1": "2400.00",
      "Sp1": "0.00",
      "Bp2": "2399.00",
      "Sp2": "0.00",
      "Bp3": "0.00",
      "Sp3": "0.00",
      "Bp4": "0.00",
      "Sp4": "0.00",
      "Bp5": "0.00",
      "Sp5": "0.00",
      "Bq1": "39",
      "Sq1": "0",
      "Bq2": "2",
      "Sq2": "0",
      "Bq3": "0",
      "Sq3": "0",
      "Bq4": "0",
      "Sq4": "0",
      "Bq5": "0",
      "Sq5": "0",
      "Bo1": "39",
      "So1": "0",
      "Bo2": "2",
      "So2": "0",
      "Bo3": "0",
      "So3": "0",
      "Bo4": "0",
      "So4": "0",
      "Bo5": "0",
      "So5": "0",
      "Emsg": null,
      "Lut": "1762931282",
      "Toi": null,
      "C": "2589.90",
      "Ap": "2469.31",
      "Tbq": "41",
      "Tsq": "0"
    }
  }
}
```

## 2.6 GET SECURITY INFORMATION

### DESCRIPTION
Allow to get script information.

### URL
```
<protocol>://BaseUrl/PlaceOrders/GetSecurityInfo
```

### INPUT

| S.No. | Parameter      | Description                                              | Mandatory/Comments |
|-------|----------------|----------------------------------------------------------|--------------------|
| 1     | Uid            | User Id/Client Code                                      | Yes                |
| 2     | Exch           | Exchange                                                 | Yes                |
| 3     | Token          | Scrip Token                                              | Yes                |
| 4     | IsLinkedScrip  | Fetch Linked Scrips Data for NSE and BSE (`True`/`False`) | No                 |

### SAMPLE REQUEST

```json
{
  "Uid": "DEMO",
  "Exch": "NSE",
  "Token": "25",
  "IsLinkedScrip": true
}
```

### RESPONSE

| S.No. | Parameter       | Description                         |
|-------|-----------------|-------------------------------------|
| 1     | ResponseId      | Response Id                         |
| 2     | ResponseMessage | Response Message                    |
| 3     | Data            | Object of Response (see DATA table) |

### DATA

| S.No. | Parameter  | Description                                                           |
|-------|------------|-----------------------------------------------------------------------|
| 1     | Stat       | `Ok` / `Not_Ok` — Success or failure indication                       |
| 2     | Request_time | Request time — present only in a successful response                |
| 3     | Exch       | Exchange                                                              |
| 4     | Tsym       | Trading Symbol                                                        |
| 5     | Cname      | Company Name                                                          |
| 6     | Symnam     | Symbol Name                                                           |
| 7     | Seg        | Segment                                                               |
| 8     | Exd        | Expiry Date                                                           |
| 9     | Instname   | Instrument Name                                                       |
| 10    | Strprc     | Strike Price                                                          |
| 11    | Optt       | Option Type                                                           |
| 12    | Isin       | ISIN                                                                  |
| 13    | Ti         | Tick Size                                                             |
| 14    | Ls         | Lot Size                                                              |
| 15    | Pp         | Price precision                                                       |
| 16    | Mult       | Multiplier                                                            |
| 17    | Gp_nd      | `gn/gd * pn/pd` (text format)                                         |
| 18    | Prcunt     | Price Units                                                           |
| 19    | Prcqqty    | Price Quote Qty                                                       |
| 20    | Trdunt     | Trade Units                                                           |
| 21    | Delunt     | Delivery Units                                                        |
| 22    | Frzqty     | Freeze Qty                                                            |
| 23    | Gsmind     | Scrip Update GSM Ind                                                  |
| 24    | Elmbmrg    | Elm Buy Margin                                                        |
| 25    | Elmsmrg    | Elm Sell Margin                                                       |
| 26    | Addbmrg    | Additional Long Margin                                                |
| 27    | Addsmrg    | Additional Short Margin                                               |
| 28    | Splbmrg    | Special Long Margin                                                   |
| 29    | Splsmrg    | Special Short Margin                                                  |
| 30    | Delmrg     | Delivery Margin                                                       |
| 31    | Tenmrg     | Tender Margin                                                         |
| 32    | Tenstrd    | Tender Start Date                                                     |
| 33    | Tenendd    | Tender End Date                                                       |
| 34    | Exestrd    | Exercise Start Date                                                   |
| 35    | Exeendd    | Exercise End Date                                                     |
| 36    | Mkt_t      | Market type                                                           |
| 37    | Issue_d    | Issue date                                                            |
| 38    | Listing_d  | Listing date                                                          |
| 39    | Last_trd_d | Last trading date                                                     |
| 40    | Elmmrg     | Elm Margin                                                            |
| 41    | Varmrg     | Var Margin                                                            |
| 42    | Expmrg     | Exposure Margin                                                       |
| 43    | Token      | Contract Token                                                        |
| 44    | Prcftr_d   | `((GN / GD) * (PN/PD))` — actual value for calculations              |
| 45    | Weekly     | Weekly Option — `W1`, `W2`, `W3`, `W4` th week                       |
| 46    | Nontrd     | Non tradable instruments                                              |
| 47    | Prcftr     | Price Factor                                                          |
| 48    | Emsg       | Error Message                                                         |
| 49    | ord_msg    | Message when placing order in GSM scrips                              |
| 50    | Equls      | For Linked Scrips Response (see EQULS table)                          |

### EQULS

| S.No. | Parameter | Description                                                          |
|-------|-----------|----------------------------------------------------------------------|
| 1     | Exch      | Exchange (`NSE`, `BSE`, ...)                                         |
| 2     | Tsym      | Trading symbol of the scrip (contract)                               |
| 3     | Token     | Scrip Token                                                          |
| 4     | Pp        | Price precision                                                      |
| 5     | Ti        | Tick size                                                            |
| 6     | Ls        | Lot size                                                             |
| 7     | Mult      | Contract price multiplier (used for order value calculation)         |

### SAMPLE RESPONSE

```json
{
  "StatusCode": 200,
  "Message": "Request successful.",
  "IsError": false,
  "ResponseException": null,
  "Result": {
    "ResponseId": 1,
    "ResponseMessage": "Executed successfully",
    "Data": {
      "Request_time": "12:10:01 13-11-2025",
      "Stat": "Ok",
      "Exch": "NSE",
      "Tsym": "ADANIENT-EQ",
      "Cname": "ADANI ENTERPRISES LIMITED",
      "symname": "ADANIENT",
      "Seg": "EQT",
      "Exd": null,
      "Instname": "EQ",
      "Strprc": null,
      "Optt": null,
      "Isin": "INE423A01024",
      "Ti": "0.10",
      "Ls": "1",
      "Pp": "2",
      "Mult": "1",
      "Gp_nd": null,
      "Prcunt": null,
      "Prcqqty": null,
      "Trdunt": null,
      "Delunt": null,
      "Frzqty": "39242",
      "Gsmind": null,
      "Elmbmrg": null,
      "Elmsmrg": null,
      "Addbmrg": null,
      "Addsmrg": null,
      "Splbmrg": "16.22",
      "Splsmrg": "3.50",
      "Delmrg": "60.00",
      "Tenmrg": null,
      "Tenstrd": null,
      "Tenendd": null,
      "Exestrd": null,
      "Exeendd": null,
      "Mkt_t": null,
      "Issue_d": "10-05-1995",
      "Listing_d": null,
      "Last_trd_d": null,
      "Elmmrg": "0.00",
      "Varmrg": "25.00",
      "Expmrg": null,
      "Token": "25",
      "Prcftr_d": "(1 / 1 ) * (1 / 1)",
      "Weekly": null,
      "Nontrd": null,
      "Prcftr": "1.000000",
      "Emsg": null,
      "ord_msg": null,
      "Equls": [
        {
          "Exch": "NSE",
          "Tsym": "ADANIENT-EQ",
          "Token": "25",
          "Pp": "2",
          "Ti": "0.10",
          "Ls": "1",
          "Mult": "1"
        },
        {
          "Exch": "BSE",
          "Tsym": "ADANIENT",
          "Token": "512599",
          "Pp": "2",
          "Ti": "0.05",
          "Ls": "1",
          "Mult": "1"
        },
        {
          "Exch": "BSE",
          "Tsym": "ADANIENT#",
          "Token": "112599",
          "Pp": "2",
          "Ti": "0.05",
          "Ls": "1",
          "Mult": "1"
        }
      ]
    }
  }
}
```

---

## 2.7 SQUARE OFF ORDER

### DESCRIPTION
Allow to Multiple Square Off Order.

### URL
```
<protocol>://BaseUrl/PlaceOrders/SquareOffOrder
```

### INPUT

| S.No. | Parameter     | Description                                  | Mandatory/Comments |
|-------|---------------|----------------------------------------------|--------------------|
| 1     | Uid           | User Id/Client Code                          | Yes                |
| 2     | SqOffOrderReq | Object of Request (see DATA table)           | Yes                |
| 3     | App_inst_id   | App Install Id                               | No                 |

### DATA (SqOffOrderReq)

| S.No. | Parameter | Description                                | Mandatory/Comments |
|-------|-----------|--------------------------------------------|--------------------|
| 1     | Exch      | Exchange                                   | Yes                |
| 2     | Tsym      | Unique id of contract on which order to be placed | Yes          |
| 3     | Qty       | Order Quantity                             | Yes                |
| 4     | Prd       | Product name                               | Yes                |
| 5     | Trantype  | Transaction type (`B` → BUY, `S` → SELL)  | Yes                |

### SAMPLE REQUEST

```json
{
  "Uid": "DEMO",
  "SqOffOrderReq": [
    {
      "Exch": "NSE",
      "Tsym": "DRREDDY-EQ",
      "Qty": "1",
      "Prd": "C",
      "Trantype": "S"
    }
  ],
  "App_inst_id": "95FC40A3-8295-45D0-85A2-5B1A3B383CB5"
}
```

### RESPONSE

| S.No. | Parameter | Description                         |
|-------|-----------|-------------------------------------|
| 1     | TotalRows | Number of rows in list              |
| 2     | Data      | Object of Response (see DATA table) |

### DATA (Response)

| S.No. | Parameter       | Description                         |
|-------|-----------------|-------------------------------------|
| 1     | ResponseId      | Response Id                         |
| 2     | ResponseMessage | Response Message                    |
| 3     | Data            | Object of Response (see DATA table) |

### DATA (Inner)

| S.No. | Parameter    | Description    |
|-------|--------------|----------------|
| 1     | Exch         | Exchange       |
| 2     | Tsym         | Trading Symbol |
| 3     | Prd          | Product name   |
| 4     | Stat         | `Ok` / `Not_Ok` |
| 5     | Request_time | Request time   |
| 6     | NorenOrdNo   | Order Number   |
| 7     | Emsg         | Error Message  |

### SAMPLE RESPONSE

```json
{
  "StatusCode": 200,
  "Message": "Request successful.",
  "IsError": false,
  "ResponseException": null,
  "Result": {
    "TotalRows": 0,
    "Data": [
      {
        "ResponseId": 1,
        "ResponseMessage": "Order placed successfully",
        "Data": {
          "Exch": "NSE",
          "Tsym": "DRREDDY-EQ",
          "Prd": "C",
          "Stat": "Ok",
          "Request_time": "14:38:52 17-11-2025",
          "NorenOrdNo": "25111700000044",
          "Emsg": null
        }
      }
    ]
  }
}
```

# 3. ORDERS BOOK

## 3.1 GET ORDER BOOK LIST

### DESCRIPTION
Allow to get order book list.

### URL
```
<protocol>://BaseUrl/OrderBook/GetOrderBookList
```

### INPUT

| S.No. | Parameter | Description                                                              | Mandatory/Comments |
|-------|-----------|--------------------------------------------------------------------------|--------------------|
| 1     | Uid       | User Id/Client Code                                                      | Yes                |
| 2     | Prd       | Product name                                                             | No                 |

### SAMPLE REQUEST

```json
{
  "Uid": "DEMO",
  "prd": ""
}
```

### RESPONSE

| S.No. | Parameter       | Description                         |
|-------|-----------------|-------------------------------------|
| 1     | ResponseId      | Response Id                         |
| 2     | ResponseMessage | Response Message                    |
| 3     | Data            | Object of Response (see DATA table) |

### DATA

| S.No. | Parameter      | Description                                                                                                    |
|-------|----------------|----------------------------------------------------------------------------------------------------------------|
| 1     | Stat           | Order book success or failure indication                                                                       |
| 2     | Uid            | Logged in User Id                                                                                              |
| 3     | Actid          | Login user's account ID                                                                                        |
| 4     | Exch           | Exchange Segment                                                                                               |
| 5     | Tsym           | Trading symbol / contract on which order is placed                                                             |
| 6     | norenordno     | Noren Order Number                                                                                             |
| 7     | Prc            | Order Price                                                                                                    |
| 8     | Qty            | Order Quantity                                                                                                 |
| 9     | Mkt_Protection | Market Protection percentage                                                                                   |
| 10    | Prd            | Display product alias name, using `prarr` returned in user details                                             |
| 11    | S_Prdt_Ali     | Product display name                                                                                           |
| 12    | Status         | Order status                                                                                                   |
| 13    | Trantype       | Transaction type of the order                                                                                  |
| 14    | Prctyp         | Price type                                                                                                     |
| 15    | Fillshares     | Total Traded Quantity of this order (will not be present if no trades for this order)                          |
| 16    | Avgprc         | Average trade price of total traded quantity (will not be present if no trades for this order)                 |
| 17    | Rejreason      | If order is rejected, reason in text form                                                                      |
| 18    | Exchordid      | Exchange Order Number                                                                                          |
| 19    | Cancelqty      | Cancelled quantity for order which is in status cancelled                                                      |
| 20    | Remarks        | Any message entered during order entry                                                                         |
| 21    | Dscqty         | Order disclosed quantity                                                                                       |
| 22    | Trgprc         | Order trigger price                                                                                            |
| 23    | Ret            | Order validity                                                                                                 |
| 24    | Bpprc          | Book Profit Price applicable only if product is selected as `B` (Bracket order)                               |
| 25    | Blprc          | Book loss Price applicable only if product is selected as `H` and `B` (High Leverage and Bracket order)        |
| 26    | Trailprc       | Trailing Price applicable only if product is selected as `H` and `B` (High Leverage and Bracket order)         |
| 27    | Amo            | `Yes` / `No`                                                                                                   |
| 28    | Pp             | Price precision                                                                                                |
| 29    | Ti             | Tick size                                                                                                      |
| 30    | Ls             | Lot size                                                                                                       |
| 31    | Token          | Contract Token                                                                                                 |
| 32    | Norentm        | Noren time stamp                                                                                               |
| 33    | Ordenttm       | Order entry time                                                                                               |
| 34    | Exch_tm        | Exchange update time                                                                                           |
| 35    | Snoordt        | `0` for profit leg and `1` for stoploss leg                                                                    |
| 36    | Snonum         | Present for product `H` and `B`; only if it is profit/sl order                                                |
| 37    | Prcftr         | Contract price factor `(GN*PN)/(GD*PD)` (used for order value calculation)                                    |
| 38    | Mult           | Contract price multiplier (used for order value calculation)                                                   |
| 39    | Dname          | Broker specific contract display name, present only if applicable                                              |
| 40    | Cname          | Company Name                                                                                                   |
| 41    | Rqty           | To be used in get margin from modify window                                                                    |
| 42    | Rprc           | To be used in get margin from modify window                                                                    |
| 43    | Rtrgprc        | To be used in get margin from modify window, for `H`/`B` products only                                        |
| 44    | Rblprc         | To be used in get margin from modify window, for `H`/`B` products only                                        |
| 45    | Rorgqty        | To be used in get margin from modify window                                                                    |
| 46    | Rorgprc        | To be used in get margin from modify window                                                                    |
| 47    | Orgtrgprc      | To be used in get margin from modify window, for `H`/`B` products only                                        |
| 48    | Orgblprc       | To be used in get margin from modify window, for `H`/`B` products only                                        |
| 49    | Algo_Id        | Algo Id                                                                                                        |
| 50    | Algo_Name      | Algo Name                                                                                                      |
| 51    | Brnchid        | Region Id                                                                                                      |
| 52    | Instname       | Instrument Name                                                                                                |
| 53    | Ordersource    | Order Source                                                                                                   |
| 54    | Symname        | Symbol Name                                                                                                    |
| 55    | Rejby          | If an order is rejected, indicates from where it was rejected                                                  |

### SAMPLE RESPONSE

```json
{
  "StatusCode": 200,
  "Message": "Request successful.",
  "IsError": false,
  "ResponseException": null,
  "Result": {
    "ResponseId": 1,
    "ResponseMessage": "",
    "Data": [
      {
        "Stat": "Ok",
        "Uid": "DEMO",
        "Actid": "DEMO",
        "Exch": "NSE",
        "Tsym": "PNB-EQ",
        "norenordno": "22072100000038",
        "Prc": "0.01",
        "Qty": "1",
        "Mkt_Protection": null,
        "Prd": "I",
        "S_Prdt_Ali": "MIS",
        "status": "CANCELED",
        "Trantype": "S",
        "Prctyp": "LMT",
        "Fillshares": null,
        "Avgprc": null,
        "Rejreason": null,
        "Exchordid": "5",
        "Cancelqty": "1",
        "Remarks": null,
        "Dscqty": "0",
        "Trgprc": null,
        "Ret": "DAY",
        "Bpprc": null,
        "Blprc": null,
        "Trailprc": null,
        "Amo": null,
        "Pp": "2",
        "Ti": "0.05",
        "Ls": "1",
        "Token": "10666",
        "Norentm": "18:21:25 27-11-2025",
        "Ordenttm": "1658403157",
        "Exch_tm": "18:21:25 27-11-2025",
        "Snoordt": null,
        "Snonum": null,
        "Prcftr": "1.000000",
        "Mult": "1",
        "Dname": null,
        "Cname": "Punjab National Bank",
        "Rqty": "1",
        "Rprc": "31.85",
        "Rtrgprc": null,
        "Rblprc": null,
        "Rorgqty": null,
        "Rorgprc": null,
        "Orgtrgprc": null,
        "Orgblprc": null,
        "Algo_Id": "123456",
        "Algo_Name": null,
        "Brnchid": "OL",
        "Instname": "EQ",
        "Ordersource": "API",
        "Symname": "PNB",
        "Rejby": ""
      }
    ]
  }
}
```

---

## 4.2 EXIT SNO ORDER

### DESCRIPTION
Allow to exit SNO order.

### URL
```
<protocol>://BaseUrl/OrderBook/ExitSNO
```

### INPUT

| S.No. | Parameter  | Description                                                              | Mandatory/Comments |
|-------|------------|--------------------------------------------------------------------------|--------------------|
| 1     | Norenordno | Noren order number                                                       | Yes                |
| 2     | Prd        | Allowed for only `H` and `B` products (Cover order and Bracket order)    | Yes                |
| 3     | Uid        | User id of the logged in user                                            | Yes                |

### SAMPLE REQUEST

```json
{
  "Norenordno": "35061700000149",
  "Prd": "H",
  "Uid": "DEMO"
}
```

### RESPONSE

| S.No. | Parameter       | Description                         |
|-------|-----------------|-------------------------------------|
| 1     | ResponseId      | Response Id                         |
| 2     | ResponseMessage | Response Message                    |
| 3     | Data            | Object of Response (see DATA table) |

### DATA

| S.No. | Parameter    | Description                                                        |
|-------|--------------|--------------------------------------------------------------------|
| 1     | Stat         | Cancel order success or failure indication                         |
| 2     | Dmsg         | Display message (present only in case of success)                  |
| 3     | Request_time | Response received time                                             |
| 4     | Emsg         | This will be present only if Order cancellation fails              |

### SAMPLE RESPONSE

```json
{
  "StatusCode": 200,
  "Message": "Request successful.",
  "IsError": false,
  "ResponseException": null,
  "Result": {
    "ResponseId": 1,
    "ResponseMessage": null,
    "Data": {
      "Stat": "Ok",
      "Dmsg": "success",
      "Request_time": "13:14:36 26-11-2025",
      "Emsg": null
    }
  }
}
```

# 4. POSITION BOOK

## 5.1 GET POSITION BOOK LIST

### DESCRIPTION
Allow to get position book list.

### URL
```
<protocol>://BaseUrl/PositionBook/GetPositionBookList
```

### INPUT

| S.No. | Parameter | Description       | Mandatory/Comments |
|-------|-----------|-------------------|--------------------|
| 1     | Uid       | Logged in User Id | Yes                |

### SAMPLE REQUEST

```json
{
  "Uid": "DEMO"
}
```

### RESPONSE

| S.No. | Parameter       | Description                         |
|-------|-----------------|-------------------------------------|
| 1     | ResponseId      | Response Id                         |
| 2     | ResponseMessage | Response Message                    |
| 3     | Data            | Object of Response (see DATA table) |

### DATA

| S.No. | Parameter      | Description                                                                                                          |
|-------|----------------|----------------------------------------------------------------------------------------------------------------------|
| 1     | Stat           | Position book success or failure indication                                                                          |
| 2     | Exch           | Exchange segment                                                                                                     |
| 3     | Tsym           | Trading symbol / contract                                                                                            |
| 4     | Token          | Contract token                                                                                                       |
| 5     | Uid            | User Id                                                                                                              |
| 6     | Actid          | Account Id                                                                                                           |
| 7     | Prd            | Product name to be shown                                                                                             |
| 8     | S_Prdt_Ali     | Product display name                                                                                                 |
| 9     | Netqty         | Net Position quantity                                                                                                |
| 10    | Netavgprc      | Net position average price                                                                                           |
| 11    | Dayavgprc      | Day average price                                                                                                    |
| 12    | Daybuyqty      | Day Buy Quantity                                                                                                     |
| 13    | Daysellqty     | Day Sell Quantity                                                                                                    |
| 14    | Daybuyavgprc   | Day Buy average price                                                                                                |
| 15    | Daysellavgprc  | Day Sell average price                                                                                               |
| 16    | Daybuyamt      | Day Buy Amount                                                                                                       |
| 17    | Daysellamt     | Day Sell Amount                                                                                                      |
| 18    | Cfbuyqty       | Carry Forward Buy Quantity                                                                                           |
| 19    | Cforgavgprc    | Original Avg Price                                                                                                   |
| 20    | Cfsellqty      | Carry Forward Sell Quantity                                                                                          |
| 21    | Cfbuyavgprc    | Carry Forward Buy average price                                                                                      |
| 22    | Cfsellavgprc   | Carry Forward Sell average price                                                                                     |
| 23    | Cfbuyamt       | Carry Forward Buy Amount                                                                                             |
| 24    | Cfsellamt      | Carry Forward Sell Amount                                                                                            |
| 25    | Totbuyamt      | Total Buy Amount                                                                                                     |
| 26    | Totsellamt     | Total Sell Amount                                                                                                    |
| 27    | Totbuyavgprc   | Total Buy Avg Price                                                                                                  |
| 28    | Totsellavgprc  | Total Sell Avg Price                                                                                                 |
| 29    | Lp             | LTP                                                                                                                  |
| 30    | Rpnl           | Realized PNL                                                                                                         |
| 31    | Urmtom         | Unrealized MTOM. (Can be recalculated in LTP update: `netqty * (lp from web socket - netavgprc) * prcftr`)          |
| 32    | Bep            | Break even price                                                                                                     |
| 33    | Openbuyqty     | Open Buy Quantity                                                                                                    |
| 34    | Opensellqty    | Open Sell Quantity                                                                                                   |
| 35    | Openbuyamt     | Open Buy Amount                                                                                                      |
| 36    | Opensellamt    | Open Sell Amount                                                                                                     |
| 37    | Openbuyavgprc  | Open Buy average price                                                                                               |
| 38    | Opensellavgprc | Open Sell average price                                                                                              |
| 39    | Mult           | Contract price multiplier (used for order value calculation)                                                         |
| 40    | Pp             | Price precision                                                                                                      |
| 41    | Prcftr         | `gn*pn/(gd*pd)`                                                                                                      |
| 42    | Ti             | Tick size                                                                                                            |
| 43    | Ls             | Lot size                                                                                                             |
| 44    | Instname       | Instrument Name                                                                                                      |
| 45    | Upldprc        | Upload price                                                                                                         |
| 46    | Netupldprc     | Net Upload Price                                                                                                     |
| 47    | Request_time   | Present only in a failure response                                                                                   |
| 48    | Cname          | Company Name                                                                                                         |
| 49    | Dname          | Broker specific contract display name, present only if applicable                                                    |
| 50    | Cforgavgamt    | Carry Forward Original Avg Amount                                                                                    |
| 51    | Cforgavgtype   | Carry Forward Original Avg Type                                                                                      |
| 52    | CForgbuyqty    | Carry Forward Original Buy Quantity                                                                                  |
| 53    | CForgsellqty   | Carry Forward Original Sell Quantity                                                                                 |
| 54    | Frzqty         | Freeze Quantity                                                                                                      |

### SAMPLE RESPONSE

```json
{
  "StatusCode": 200,
  "Message": "Request successful.",
  "IsError": false,
  "ResponseException": null,
  "Result": {
    "ResponseId": 1,
    "ResponseMessage": "",
    "Data": [
      {
        "Stat": "Ok",
        "Exch": "NSE",
        "Tsym": "TATASTEEL-EQ",
        "Token": "3499",
        "Uid": "DEMO",
        "Actid": "DEMO",
        "Prd": "I",
        "S_Prdt_Ali": "MIS",
        "Netqty": "100",
        "Netavgprc": "166.00",
        "Dayavgprc": "166.00",
        "Daybuyqty": "100",
        "Daysellqty": "0",
        "Daybuyavgprc": "166.00",
        "Daysellavgprc": "0.00",
        "Daybuyamt": "16600.00",
        "Daysellamt": "0.00",
        "Cfbuyqty": "0",
        "Cforgavgprc": null,
        "Cfsellqty": "0",
        "Cfbuyavgprc": "0.00",
        "Cfsellavgprc": "0.00",
        "Cfbuyamt": "0.00",
        "Cfsellamt": "0.00",
        "Totbuyamt": "16600.00",
        "Totsellamt": "0.00",
        "Totbuyavgprc": "166.00",
        "Totsellavgprc": "0.00",
        "Lp": "166.81",
        "Rpnl": "-0.00",
        "Urmtom": "81.00",
        "Bep": "166.00",
        "Openbuyqty": "0",
        "Opensellqty": "0",
        "Openbuyamt": "0.00",
        "Opensellamt": "0.00",
        "Openbuyavgprc": "0.00",
        "Opensellavgprc": "0.00",
        "Mult": "1",
        "Pp": "2",
        "Prcftr": "1.000000",
        "Ti": "0.01",
        "Ls": "1",
        "Instname": "EQ",
        "Upldprc": "0.00",
        "Netupldprc": "166.00",
        "Request_time": null,
        "Cname": "TATA STEEL LIMITED",
        "Dname": null,
        "Cforgavgamt": null,
        "Cforgavgtype": null,
        "CForgbuyqty": null,
        "CForgsellqty": null,
        "Frzqty": "599209"
      }
    ]
  }
}
```

---

## 5.2 GET POSITION CONVERSION

### DESCRIPTION
Allow to convert order position.

### URL
```
<protocol>://BaseUrl/PositionBook/PositionConversion
```

### INPUT

| S.No. | Parameter | Description                                             | Mandatory/Comments |
|-------|-----------|---------------------------------------------------------|--------------------|
| 1     | Exch      | Exchange                                                | Yes                |
| 2     | Tsym      | Trading symbol / contract                               | Yes                |
| 3     | NetQty    | Net Quantity (CFQty + DayQty)                           | Yes                |
| 4     | CFQty     | CF Quantity                                             | Yes                |
| 5     | DayQty    | Day Quantity                                            | Yes                |
| 6     | CReqQty   | Request Quantity to be converted                        | Yes                |
| 7     | Uid       | Logged in User Id                                       | Yes                |
| 8     | Prd       | Product to which the user wants to convert position     | No                 |
| 9     | Prevprd   | Original product of the position                        | Yes                |
| 10    | Trantype  | Transaction type                                        | Yes                |

### SAMPLE REQUEST

```json
{
  "Exch": "CDS",
  "Tsym": "USDINR26AUG22C80",
  "NetQty": 5000,
  "CFQty": -5,
  "DayQty": 0,
  "CReqQty": -5,
  "Uid": "DEMO",
  "Prd": "I",
  "Prevprd": "M",
  "Trantype": "S"
}
```

### RESPONSE

| S.No. | Parameter       | Description      |
|-------|-----------------|------------------|
| 1     | ResponseId      | Response Id      |
| 2     | ResponseMessage | Response Message |

### SAMPLE RESPONSE

```json
{
  "StatusCode": 200,
  "Message": "Request successful.",
  "IsError": false,
  "ResponseException": null,
  "Result": {
    "ResponseId": 1,
    "ResponseMessage": "Product conversion successfully done."
  }
}
```

---

# 5. TRADE BOOK

## 6.1 GET TRADE BOOK

### DESCRIPTION
Allow to get trade book list.

### URL
```
<protocol>://BaseUrl/TradeBook/GetTradeBookList
```

### INPUT

| S.No. | Parameter | Description       | Mandatory/Comments |
|-------|-----------|-------------------|--------------------|
| 1     | Uid       | Logged in User Id | Yes                |

### SAMPLE REQUEST

```json
{
  "Uid": "DEMO"
}
```

### RESPONSE

| S.No. | Parameter       | Description                         |
|-------|-----------------|-------------------------------------|
| 1     | ResponseId      | Response Id                         |
| 2     | ResponseMessage | Response Message                    |
| 3     | Data            | Object of Response (see DATA table) |

### DATA

| S.No. | Parameter    | Description                                                                              |
|-------|--------------|------------------------------------------------------------------------------------------|
| 1     | Stat         | Order book success or failure indication                                                 |
| 2     | Exch         | Exchange Segment                                                                         |
| 3     | Tsym         | Trading symbol / contract on which order is placed                                       |
| 4     | Norenordno   | Order Number                                                                             |
| 5     | Qty          | Order Quantity                                                                           |
| 6     | Prd          | Display product alias name, using `prarr` returned in user details                       |
| 7     | S_Prdt_Ali   | Product display name                                                                     |
| 8     | Trantype     | Transaction type of the order (`B`/`S`)                                                  |
| 9     | Prctyp       | Price type (`LMT`/`MKT`)                                                                 |
| 10    | Fillshares   | Total Traded Quantity of this order                                                      |
| 11    | Avgprc       | Average trade price of total traded quantity                                             |
| 12    | Exchordid    | BTST Collateral quantity                                                                 |
| 13    | Remarks      | Holding used today                                                                       |
| 14    | Ret          | Average price uploaded along with holdings                                               |
| 15    | Uid          | Logged in User Id                                                                        |
| 16    | Actid        | Login user's account ID                                                                  |
| 17    | Pp           | Price precision                                                                          |
| 18    | Ti           | Tick size                                                                                |
| 19    | Ls           | Lot size                                                                                 |
| 20    | CstFrm       | Custom Firm                                                                              |
| 21    | Fltm         | Fill Time                                                                                |
| 22    | Flid         | Fill ID                                                                                  |
| 23    | Flqty        | Fill Qty                                                                                 |
| 24    | Flprc        | Fill Price                                                                               |
| 25    | Ordersource  | Order Source                                                                             |
| 26    | Token        | Token                                                                                    |
| 27    | Norentm      | Noren time stamp                                                                         |
| 28    | Exch_tm      | Exchange update time                                                                     |
| 29    | Snoordt      | `0` for profit leg and `1` for stoploss leg                                              |
| 30    | Snonum       | Present for product `H` and `B`; only if it is profit/sl order                          |
| 31    | Prc          | Order Price                                                                              |
| 32    | Mult         | Multiplier                                                                               |
| 33    | Request_time | Response received time                                                                   |
| 34    | Emsg         | Error message                                                                            |

### SAMPLE RESPONSE

```json
{
  "StatusCode": 200,
  "Message": "Request successful.",
  "IsError": false,
  "ResponseException": null,
  "Result": {
    "ResponseId": 1,
    "ResponseMessage": "",
    "Data": [
      {
        "Stat": "Ok",
        "Exch": "NSE",
        "Tsym": "PNB-EQ",
        "Norenordno": "25090500000015",
        "Qty": "79",
        "Prd": "I",
        "S_Prdt_Ali": "MIS",
        "Trantype": "B",
        "Prctyp": "LMT",
        "Fillshares": "79",
        "Avgprc": "105.00",
        "Exchordid": "1200000000024468",
        "Remarks": null,
        "Ret": "DAY",
        "Uid": "DEMO",
        "Actid": "DEMO",
        "Pp": "2",
        "Ti": "0.01",
        "Ls": "1",
        "CstFrm": null,
        "Fltm": "05-09-2025 11:47:11",
        "Flid": "400002189",
        "Flqty": "79",
        "Flprc": "105.00",
        "Ordersource": null,
        "Token": "10666",
        "Norentm": "11:47:11 05-09-2025",
        "Exch_tm": "05-09-2025 11:47:11",
        "Snoordt": null,
        "Snonum": null,
        "Prc": "105.00",
        "Mult": "1"
      },
      {
        "Stat": "Ok",
        "Exch": "NSE",
        "Tsym": "PNB-EQ",
        "Norenordno": "25090500000013",
        "Qty": "49",
        "Prd": "I",
        "S_Prdt_Ali": "MIS",
        "Trantype": "B",
        "Prctyp": "LMT",
        "Fillshares": "49",
        "Avgprc": "104.00",
        "Exchordid": "1200000000024466",
        "Remarks": null,
        "Ret": "DAY",
        "Uid": "DEMO",
        "Actid": "DEMO",
        "Pp": "2",
        "Ti": "0.01",
        "Ls": "1",
        "CstFrm": null,
        "Fltm": "05-09-2025 11:46:21",
        "Flid": "400002188",
        "Flqty": "49",
        "Flprc": "104.00",
        "Ordersource": null,
        "Token": "10666",
        "Norentm": "11:46:21 05-09-2025",
        "Exch_tm": "05-09-2025 11:46:21",
        "Snoordt": null,
        "Snonum": null,
        "Prc": "104.00",
        "Mult": "1"
      }
    ]
  }
}
```
# 6. HOLDING

## 7.1 GET HOLDING

### DESCRIPTION
Allow to get holding.

### URL
```
<protocol>://BaseUrl/Holdings/GetHoldings
```

### INPUT

| S.No. | Parameter | Description       | Mandatory/Comments |
|-------|-----------|-------------------|--------------------|
| 1     | Uid       | Logged in User Id | Yes                |
| 2     | Prd       | Product name      | Yes                |

### SAMPLE REQUEST

```json
{
  "Uid": "DEMO",
  "Prd": "C"
}
```

### RESPONSE

| S.No. | Parameter       | Description                         |
|-------|-----------------|-------------------------------------|
| 1     | ResponseId      | Response Id                         |
| 2     | ResponseMessage | Response Message                    |
| 3     | Data            | Object of Response (see DATA table) |

### DATA

| S.No. | Parameter    | Description                                        |
|-------|--------------|----------------------------------------------------|
| 1     | Stat         | Holding request success or failure indication      |
| 2     | Exch_tsym    | Array of `exch_tsym` objects (see EXCH_TSYM table) |
| 3     | Holdqty      | Holding quantity                                   |
| 4     | Dpqty        | DP Holding quantity                                |
| 5     | Npoadqty     | Non POA display quantity                           |
| 6     | Colqty       | Collateral quantity                                |
| 7     | Benqty       | Beneficiary quantity                               |
| 8     | Unplgdqty    | Unpledged quantity                                 |
| 9     | Brkcolqty    | Broker Collateral                                  |
| 10    | Btstqty      | BTST quantity                                      |
| 11    | Btstcolqty   | BTST Collateral quantity                           |
| 12    | Usedqty      | Holding used today                                 |
| 13    | Upldprc      | Average price uploaded along with holdings         |
| 14    | Npoadt1Qty   | Non POA display T1 qty                             |
| 15    | Sell_amt     | Sell Amount                                        |
| 16    | Hair_cut     | HairCut                                            |
| 17    | Brk_Hair_cut | Broker HairCut                                     |
| 18    | S_prdt_ali   | Product display name                               |
| 19    | Prd          | Product name (Select from `prarr` Array)           |
| 20    | Trdqty       | Trade Quantity                                     |
| 21    | IsMTF        | For MTF                                            |
| 22    | Request_time | Response received time                             |
| 23    | Emsg         | Error message                                      |

### EXCH_TSYM

| S.No. | Parameter | Description                           |
|-------|-----------|---------------------------------------|
| 1     | Exch      | Exchange                              |
| 2     | Tsym      | Trading symbol of the scrip (contract)|
| 3     | Token     | Token of the scrip (contract)         |
| 4     | Pp        | Price precision                       |
| 5     | Ti        | Tick size                             |
| 6     | Ls        | Lot size                              |
| 7     | Isin      | ISIN                                  |
| 8     | Cname     | Company Name                          |

### SAMPLE RESPONSE

```json
{
  "StatusCode": 200,
  "Message": "Request successful.",
  "IsError": false,
  "ResponseException": null,
  "Result": {
    "ResponseId": 1,
    "ResponseMessage": "",
    "Data": [
      {
        "Stat": "Ok",
        "Exch_tsym": [
          {
            "Exch": "BSE",
            "Tsym": "ASIANTNE",
            "Token": "519532",
            "Pp": "2",
            "Ti": "0.01",
            "Ls": "1"
          }
        ],
        "Holdqty": "200",
        "Dpqty": "0",
        "Npoadqty": null,
        "Colqty": "200",
        "Benqty": "0",
        "Unplgdqty": null,
        "Brkcolqty": "0",
        "Btstqty": "0",
        "Btstcolqty": null,
        "Usedqty": "0",
        "Upldprc": "15.95"
      }
    ]
  }
}
```

---

# 7. LIMITS

## 8.1 GET LIMITS

### DESCRIPTION
Allow to get limits details.

### URL
```
<protocol>://BaseUrl/Limits/GetLimits
```

### INPUT

| S.No. | Parameter | Description       | Mandatory/Comments |
|-------|-----------|-------------------|--------------------|
| 1     | Uid       | Logged in User Id | Yes                |
| 2     | Prd       | Product name      | No                 |
| 3     | Seg       | Segment           | No                 |
| 4     | Exch      | Exchange          | No                 |

### SAMPLE REQUEST

```json
{
  "Uid": "DEMO",
  "Actid": "DEMO",
  "Prd": null,
  "Seg": null,
  "Exch": null
}
```

### RESPONSE

| S.No. | Parameter       | Description                         |
|-------|-----------------|-------------------------------------|
| 1     | ResponseId      | Response Id                         |
| 2     | ResponseMessage | Response Message                    |
| 3     | Data            | Object of Response (see DATA table) |

### DATA

#### Core Fields

| S.No. | Parameter      | Description                                                |
|-------|----------------|------------------------------------------------------------|
| 1     | Stat           | Limits success or failure indication                       |
| 2     | Actid          | Account Id                                                 |
| 3     | Prd            | Product name                                               |
| 4     | Seg            | Segment — `CM` / `FO` / `FX`                              |
| 5     | Exch           | Exchange                                                   |

#### Cash Primary Fields

| S.No. | Parameter      | Description                                                |
|-------|----------------|------------------------------------------------------------|
| 6     | Cash           | Cash Margin available                                      |
| 7     | Payin          | Total amount transferred using Payins today                |
| 8     | Payout         | Total amount requested for withdrawal today                |

#### Cash Additional Fields

| S.No. | Parameter      | Description                                                                          |
|-------|----------------|--------------------------------------------------------------------------------------|
| 9     | Brkcollamt     | Prevalued Collateral Amount                                                          |
| 10    | Unclearedcash  | Uncleared Cash (Payin through cheques)                                               |
| 11    | Daycash        | Additional leverage amount / Amount added to handle system errors — by broker        |

#### Margin Utilized

| S.No. | Parameter    | Description                    |
|-------|--------------|--------------------------------|
| 12    | Marginused   | Total margin / fund used today |
| 13    | Mtomcurper   | MTOM current percentage        |

#### Margin Used Components

| S.No. | Parameter      | Description                  |
|-------|----------------|------------------------------|
| 14    | Cbu            | CAC Buy used                 |
| 15    | Csc            | CAC Sell Credits             |
| 16    | Rpnl           | Current realized PNL         |
| 17    | Unmtom         | Current unrealized MTOM      |
| 18    | Marprt         | Covered Product margins      |
| 19    | Span           | Span used                    |
| 20    | Expo           | Exposure margin              |
| 21    | Premium        | Premium used                 |
| 22    | Varelm         | Var Elm Margin               |
| 23    | Grexpo         | Gross Exposure               |
| 24    | Greexpo_d      | Gross Exposure derivative    |
| 25    | Scripbskmar    | Scrip basket margin          |
| 26    | Addscripbskmrg | Additional scrip basket margin |
| 27    | Brokerage      | Brokerage amount             |
| 28    | Collateral     | Collateral calculated based on uploaded holdings |
| 29    | Grcoll         | Valuation of uploaded holding pre haircut        |

#### Additional Risk Limits

| S.No. | Parameter      | Description           |
|-------|----------------|-----------------------|
| 30    | Turnoverlmt    | Turn over limit       |
| 31    | Pendordvallmt  | Pending order limit   |

#### Additional Risk Indicators

| S.No. | Parameter    | Description          |
|-------|--------------|----------------------|
| 32    | Turnover     | Turnover             |
| 33    | Pendordval   | Pending Order value  |

#### Margin Used Detailed Breakup — Realized PNL

| S.No. | Parameter   | Description                                     |
|-------|-------------|-------------------------------------------------|
| 34    | Rzpnl_e_i   | Current realized PNL (Equity Intraday)          |
| 35    | Rzpnl_e_m   | Current realized PNL (Equity Margin)            |
| 36    | Rzpnl_e_c   | Current realized PNL (Equity Cash n Carry)      |
| 37    | Rzpnl_d_i   | Current realized PNL (Derivative Intraday)      |
| 38    | Rzpnl_d_m   | Current realized PNL (Derivative Margin)        |
| 39    | Rzpnl_f_i   | Current realized PNL (Derivative Margin)        |
| 40    | Rzpnl_f_m   | Current realized PNL (FX Margin)                |
| 41    | Rzpnl_c_i   | Current realized PNL (Commodity Intraday)       |
| 42    | Rzpnl_c_m   | Current realized PNL (Commodity Margin)         |

#### Margin Used Detailed Breakup — Unrealized MTOM

| S.No. | Parameter   | Description                                        |
|-------|-------------|----------------------------------------------------|
| 43    | Uzpnl_e_i   | Current unrealized MTOM (Equity Intraday)          |
| 44    | Uzpnl_e_m   | Current unrealized MTOM (Equity Margin)            |
| 45    | Uzpnl_e_c   | Current unrealized MTOM (Equity Cash n Carry)      |
| 46    | Uzpnl_d_i   | Current unrealized MTOM (Derivative Intraday)      |
| 47    | Uzpnl_d_m   | Current unrealized MTOM (Derivative Margin)        |
| 48    | Uzpnl_f_i   | Current unrealized MTOM (FX Intraday)              |
| 49    | Uzpnl_f_m   | Current unrealized MTOM (FX Margin)                |
| 50    | Uzpnl_c_i   | Current unrealized MTOM (Commodity Intraday)       |
| 51    | Uzpnl_c_m   | Current unrealized MTOM (Commodity Margin)         |

#### Margin Used Detailed Breakup — Span Margin

| S.No. | Parameter | Description                        |
|-------|-----------|------------------------------------|
| 52    | Span_d_i  | Span Margin (Derivative Intraday)  |
| 53    | Span_d_m  | Span Margin (Derivative Margin)    |
| 54    | Span_f_i  | Span Margin (FX Intraday)          |
| 55    | Span_f_m  | Span Margin (FX Margin)            |
| 56    | Span_c_i  | Span Margin (Commodity Intraday)   |
| 57    | Span_c_m  | Span Margin (Commodity Margin)     |

#### Margin Used Detailed Breakup — Exposure Margin

| S.No. | Parameter | Description                            |
|-------|-----------|----------------------------------------|
| 58    | Expo_d_i  | Exposure Margin (Derivative Intraday)  |
| 59    | Expo_d_m  | Exposure Margin (Derivative Margin)    |
| 60    | Expo_f_i  | Exposure Margin (FX Intraday)          |
| 61    | Expo_f_m  | Exposure Margin (FX Margin)            |
| 62    | Expo_c_i  | Exposure Margin (Commodity Intraday)   |
| 63    | Expo_c_m  | Exposure Margin (Commodity Margin)     |

#### Margin Used Detailed Breakup — Option Premium

| S.No. | Parameter    | Description                              |
|-------|--------------|------------------------------------------|
| 64    | Premium_d_i  | Option premium (Derivative Intraday)     |
| 65    | Premium_d_m  | Option premium (Derivative Margin)       |
| 66    | Premium_f_i  | Option premium (FX Intraday)             |
| 67    | Premium_f_m  | Option premium (FX Margin)               |
| 68    | Premium_c_i  | Option premium (Commodity Intraday)      |
| 69    | Premium_c_m  | Option premium (Commodity Margin)        |

#### Margin Used Detailed Breakup — Var Elm

| S.No. | Parameter    | Description                        |
|-------|--------------|------------------------------------|
| 70    | Varelm_e_i   | Var Elm (Equity Intraday)          |
| 71    | Varelm_e_m   | Var Elm (Equity Margin)            |
| 72    | Varelm_e_c   | Var Elm (Equity Cash n Carry)      |

#### Margin Used Detailed Breakup — Covered Product Margins

| S.No. | Parameter   | Description                                          |
|-------|-------------|------------------------------------------------------|
| 73    | Marprt_e_h  | Covered Product margins (Equity High leverage)       |
| 74    | Marprt_e_b  | Covered Product margins (Equity Bracket Order)       |
| 75    | Marprt_d_h  | Covered Product margins (Derivative High leverage)   |
| 76    | Marprt_d_b  | Covered Product margins (Derivative Bracket Order)   |
| 77    | Marprt_f_h  | Covered Product margins (FX High leverage)           |
| 78    | Marprt_f_b  | Covered Product margins (FX Bracket Order)           |
| 79    | Marprt_c_h  | Covered Product margins (Commodity High leverage)    |
| 80    | Marprt_c_b  | Covered Product margins (Commodity Bracket Order)    |

#### Margin Used Detailed Breakup — Scrip Basket Margin

| S.No. | Parameter          | Description                                              |
|-------|--------------------|----------------------------------------------------------|
| 81    | Scripbskmar_e_i    | Scrip basket margin (Equity Intraday)                    |
| 82    | Scripbskmar_e_m    | Scrip basket margin (Equity Margin)                      |
| 83    | Scripbskmar_e_c    | Scrip basket margin (Equity Cash n Carry)                |
| 84    | Addscripbskmrg_d_i | Additional scrip basket margin (Derivative Intraday)     |
| 85    | Addscripbskmrg_d_m | Additional scrip basket margin (Derivative Margin)       |
| 86    | Addscripbskmrg_f_i | Additional scrip basket margin (FX Intraday)             |
| 87    | Addscripbskmrg_f_m | Additional scrip basket margin (FX Margin)               |
| 88    | Addscripbskmrg_c_i | Additional scrip basket margin (Commodity Intraday)      |
| 89    | Addscripbskmrg_c_m | Additional scrip basket margin (Commodity Margin)        |

#### Margin Used Detailed Breakup — Brokerage

| S.No. | Parameter    | Description                              |
|-------|--------------|------------------------------------------|
| 90    | Brkage_e_i   | Brokerage (Equity Intraday)              |
| 91    | Brkage_e_m   | Brokerage (Equity Margin)                |
| 92    | Brkage_e_c   | Brokerage (Equity CAC)                   |
| 93    | Brkage_e_h   | Brokerage (Equity High Leverage)         |
| 94    | Brkage_e_b   | Brokerage (Equity Bracket Order)         |
| 95    | Brkage_d_i   | Brokerage (Derivative Intraday)          |
| 96    | Brkage_d_m   | Brokerage (Derivative Margin)            |
| 97    | Brkage_d_h   | Brokerage (Derivative High Leverage)     |
| 98    | Brkage_d_b   | Brokerage (Derivative Bracket Order)     |
| 99    | Brkage_f_i   | Brokerage (FX Intraday)                  |
| 100   | Brkage_f_m   | Brokerage (FX Margin)                    |
| 101   | Brkage_f_h   | Brokerage (FX High Leverage)             |
| 102   | Brkage_f_b   | Brokerage (FX Bracket Order)             |
| 103   | Brkage_c_i   | Brokerage (Commodity Intraday)           |
| 104   | Brkage_c_m   | Brokerage (Commodity Margin)             |
| 105   | Brkage_c_h   | Brokerage (Commodity High Leverage)      |
| 106   | Brkage_c_b   | Brokerage (Commodity Bracket Order)      |

#### Status Fields

| S.No. | Parameter    | Description                                             |
|-------|--------------|---------------------------------------------------------|
| 107   | Request_time | Present only in a successful response                   |
| 108   | Emsg         | Present only in a failure response                      |

### SAMPLE RESPONSE

```json
{
  "StatusCode": 200,
  "Message": "Request successful.",
  "IsError": false,
  "ResponseException": null,
  "Result": {
    "ResponseId": 1,
    "ResponseMessage": null,
    "Data": {
      "Stat": "Ok",
      "Actid": null,
      "Prd": null,
      "Seg": null,
      "Exch": null,
      "Cash": "0.00",
      "Payin": "0.00",
      "Payout": "0.00",
      "Brkcollamt": "0.00",
      "Unclearedcash": "0.00",
      "Daycash": "0.00",
      "Marginused": null,
      "Mtomcurper": null,
      "Cbu": null,
      "Csc": null,
      "Rpnl": null,
      "Unmtom": null,
      "Marprt": null,
      "Span": null,
      "Expo": null,
      "Premium": null,
      "Varelm": null,
      "Grexpo": null,
      "Greexpo_d": null,
      "Scripbskmar": null,
      "Addscripbskmrg": null,
      "Brokerage": null,
      "Collateral": null,
      "Grcoll": null,
      "Turnoverlmt": "8888888888888.00",
      "Pendordvallmt": "8888888888888.00",
      "Turnover": null,
      "Pendordval": null,
      "Rzpnl_e_i": null,
      "Rzpnl_e_m": null,
      "Rzpnl_e_c": null,
      "Rzpnl_d_i": null,
      "Rzpnl_d_m": null,
      "Rzpnl_f_i": null,
      "Rzpnl_f_m": null,
      "Rzpnl_c_i": null,
      "Rzpnl_c_m": null,
      "Uzpnl_e_i": null,
      "Uzpnl_e_m": null,
      "Uzpnl_e_c": null,
      "Uzpnl_d_i": null,
      "Uzpnl_d_m": null,
      "Uzpnl_f_i": null,
      "Uzpnl_f_m": null,
      "Uzpnl_c_i": null,
      "Uzpnl_c_m": null,
      "Span_d_i": null,
      "Span_d_m": null,
      "Span_f_i": null,
      "Span_f_m": null,
      "Span_c_i": null,
      "Span_c_m": null,
      "Expo_d_i": null,
      "Expo_d_m": null,
      "Expo_f_i": null,
      "Expo_f_m": null,
      "Expo_c_i": null,
      "Expo_c_m": null,
      "Premium_d_i": null,
      "Premium_d_m": null,
      "Premium_f_i": null,
      "Premium_f_m": null,
      "Premium_c_i": null,
      "Premium_c_m": null,
      "Varelm_e_i": null,
      "Varelm_e_m": null,
      "Varelm_e_c": null,
      "Marprt_e_h": null,
      "Marprt_e_b": null,
      "Marprt_d_h": null,
      "Marprt_d_b": null,
      "Marprt_f_h": null,
      "Marprt_f_b": null,
      "Marprt_c_h": null,
      "Marprt_c_b": null,
      "Scripbskmar_e_i": null,
      "Scripbskmar_e_m": null,
      "Scripbskmar_e_c": null,
      "Addscripbskmrg_d_i": null,
      "Addscripbskmrg_d_m": null,
      "Addscripbskmrg_f_i": null,
      "Addscripbskmrg_f_m": null,
      "Addscripbskmrg_c_i": null,
      "Addscripbskmrg_c_m": null,
      "Brkage_e_i": null,
      "Brkage_e_m": null,
      "Brkage_e_c": null,
      "Brkage_e_h": null,
      "Brkage_e_b": null,
      "Brkage_d_i": null,
      "Brkage_d_m": null,
      "Brkage_d_h": null,
      "Brkage_d_b": null,
      "Brkage_f_i": null,
      "Brkage_f_m": null,
      "Brkage_f_h": null,
      "Brkage_f_b": null,
      "Brkage_c_i": null,
      "Brkage_c_m": null,
      "Brkage_c_h": null,
      "Brkage_c_b": null,
      "Request_time": "16:24:56 31-08-2025",
      "Emsg": null
    }
  }
}
```
