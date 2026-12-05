"""Pick one canonical listing per instrument, so prices are comparable.

The same company trades on many venues in many currencies, and the catalogue
does not say which one is the real market — older rows came from a Trading212
bulk load that reported TSLA as an EUR instrument — so listings are resolved
against Yahoo and ranked by exchange, preferring the deepest, most-quoted
market:

    US primary  →  London  →  XETRA  →  rest of Europe  →  Canada
                →  German regional  →  depositary receipts  →  everything else

Resolution happens once per stock and is cached on the row.

`lookup` is the other direction: Yahoo search as the source of instruments we
have never stored, so the catalogue grows on demand instead of being bulk
loaded.
"""
from __future__ import annotations

from rapidfuzz import fuzz

from normalize import clean_symbol, valid_symbol

from . import yahoo

_EXCHANGE_RANK: dict[str, int] = {
    "NMS": 0, "NYQ": 0, "NGM": 0, "NCM": 0, "NAS": 0, "NYS": 0,
    "ASE": 1, "PCX": 1, "BTS": 1, "NEO": 1,
    "LSE": 2,
    "GER": 3,
    "AMS": 4, "PAR": 4, "MIL": 4, "EBS": 4, "BRU": 4, "LIS": 4, "MCE": 4,
    "STO": 4, "CPH": 4, "OSL": 4, "HEL": 4, "VIE": 4, "ISE": 4,
    "TOR": 5, "VAN": 6, "CNQ": 6,
    "FRA": 7, "STU": 7, "MUN": 7, "BER": 7, "DUS": 7, "HAM": 7, "HAN": 7, "GETTEX": 7,
    "IOB": 8,
    "TYO": 9, "JPX": 9, "HKG": 9, "SHH": 9, "SHZ": 9, "KSC": 9, "KOE": 9,
    "TAI": 9, "ASX": 9, "NSI": 9, "BSE": 9, "SES": 9, "NZE": 9,
    "SAO": 10, "MEX": 10, "JNB": 10, "TLV": 10, "IST": 10, "WSE": 10,
}
_UNKNOWN_EXCHANGE_RANK = 12

_US_EXCHANGES = frozenset({"NMS", "NYQ", "NGM", "NCM", "NAS", "NYS", "ASE", "PCX", "BTS"})

_ALLOWED_TYPES = frozenset({"EQUITY", "ETF", "MUTUALFUND", "INDEX"})

# WORKAROUND: see ADR-0015
_NAME_MATCH_FLOOR = 55

_DERIVATIVE_MARKERS = (
    "leverage shares", "leveraged", " -1x", " -2x", " -3x", " 1x ", " 2x ", " 3x ",
    "inverse", "short ", "etp", "etn", "certificate", "warrant", "turbo",
    "call option", "put option", "options ",
)


def exchange_rank(exchange: str | None) -> int:
    if not exchange:
        return _UNKNOWN_EXCHANGE_RANK
    return _EXCHANGE_RANK.get(exchange.upper(), _UNKNOWN_EXCHANGE_RANK)


def is_us_listing(exchange: str | None) -> bool:
    return bool(exchange) and exchange.upper() in _US_EXCHANGES


def _looks_derivative(text: str) -> bool:
    lowered = f" {text.lower()} "
    return any(marker in lowered for marker in _DERIVATIVE_MARKERS)


# WORKAROUND: see ADR-0015
_INTL_BOARD_PENALTY = 6


def _ranked(symbol: str, exchange: str | None) -> int:
    rank = exchange_rank(exchange)
    if (exchange or "").upper() == "LSE" and symbol[:1].isdigit():
        rank += _INTL_BOARD_PENALTY
    return rank


def name_score(catalogue_name: str, candidate: dict) -> int:
    """How confident we are that a Yahoo hit is the same company."""
    names = [candidate.get("longname"), candidate.get("shortname")]
    return max(
        (fuzz.token_set_ratio(catalogue_name.lower(), n.lower()) for n in names if n),
        default=0,
    )


def score_candidates(short_name: str, catalogue_name: str, candidates: list[dict]) -> list[dict]:
    """Filter to plausible listings of this company and rank them.

    Pure function: the whole exchange hierarchy is testable without a network.
    """
    symbol_upper = clean_symbol(short_name)
    catalogue_is_derivative = _looks_derivative(catalogue_name)
    scored = []

    for candidate in candidates:
        symbol = candidate.get("symbol")
        if not symbol or (candidate.get("quoteType") or "").upper() not in _ALLOWED_TYPES:
            continue

        matched_name = name_score(catalogue_name, candidate)
        exact_symbol = symbol.upper() == symbol_upper

        # WORKAROUND: see ADR-0015
        if not (matched_name >= _NAME_MATCH_FLOOR or exact_symbol):
            continue

        candidate_text = f"{candidate.get('longname') or ''} {candidate.get('shortname') or ''}"
        if _looks_derivative(candidate_text) != catalogue_is_derivative:
            continue

        scored.append({
            "symbol": symbol,
            "exchange": candidate.get("exchange"),
            "name": candidate.get("longname") or candidate.get("shortname") or catalogue_name,
            "quote_type": (candidate.get("quoteType") or "").upper(),
            "sector": candidate.get("sector"),
            "industry": candidate.get("industry"),
            "rank": _ranked(symbol, candidate.get("exchange")),
            "name_score": matched_name,
            "exact_symbol": exact_symbol,
        })

    scored.sort(key=lambda c: (
        c["rank"],
        -c["name_score"],
        0 if c["exact_symbol"] else 1,
        len(c["symbol"]),
    ))
    return scored


def resolve(short_name: str, catalogue_name: str | None = None, *, validate=True) -> dict | None:
    """Find the best Yahoo listing for one of our short_names.

    Searches by ticker, then by company name if the ticker alone found nothing
    convincing (our short_names are often local codes like `6RJ0` or `TL0` that
    Yahoo has never heard of). The winner is confirmed to actually quote before
    being accepted, so we never cache a symbol that returns no data.
    """
    name = catalogue_name or short_name
    seen: dict[str, dict] = {}

    for query in _queries(short_name, name):
        for candidate in yahoo.search(query).get("quotes", []):
            symbol = candidate.get("symbol")
            if symbol and symbol not in seen:
                seen[symbol] = candidate
        ranked = score_candidates(short_name, name, list(seen.values()))
        if ranked and ranked[0]["rank"] <= 1:
            break

    ranked = score_candidates(short_name, name, list(seen.values()))
    if not ranked:
        print(f"[symbols] no listing found for {short_name} ({name})")
        return None

    if not validate:
        return ranked[0]

    for candidate in ranked[:4]:
        quote = yahoo.chart(candidate["symbol"], range_="5d", interval="1d")
        if quote and quote.get("price"):
            return {
                **candidate,
                "exchange": quote.get("exchange") or candidate["exchange"],
                "currency": quote.get("currency"),
                "quote": quote,
            }
        print(f"[symbols] {candidate['symbol']} ranked best for {short_name} but has no quote")

    return None


def _queries(short_name: str, name: str) -> list[str]:
    queries = [short_name]
    trimmed = name.strip()
    if trimmed and trimmed.lower() != short_name.lower():
        queries.append(trimmed)
    return queries


_CATALOGUE_TYPE = {
    "EQUITY": "STOCK", "ETF": "ETF", "MUTUALFUND": "FUND", "INDEX": "INDEX",
}


def lookup(query: str, limit: int = 10) -> list[dict]:
    """Catalogue-shaped rows from Yahoo search, for instruments we never stored.

    Returns dicts keyed like a `stocks` row (not saved — the caller decides),
    so they pass straight through `to_stock` alongside real rows.
    """
    hits = yahoo.search(query, quotes=limit).get("quotes") or []

    rows, seen = [], set()
    for hit in hits:
        symbol = clean_symbol(hit.get("symbol") or "")
        quote_type = (hit.get("quoteType") or "").upper()
        # WORKAROUND: see ADR-0015
        if not valid_symbol(symbol) or symbol in seen or quote_type not in _ALLOWED_TYPES:
            continue
        seen.add(symbol)
        rows.append({
            "short_name": symbol,
            "name": hit.get("longname") or hit.get("shortname") or symbol,
            "type": _CATALOGUE_TYPE.get(quote_type, quote_type),
            "exchange": hit.get("exchange"),
            "sector": hit.get("sector"),
            "industry": hit.get("industry"),
        })
    return rows
