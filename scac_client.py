#!/usr/bin/env python3
"""
SCAC Matching Client Library

A Python client library for easy integration of SCAC matching functionality.
Can be used as a module or with the API server.
"""

import requests
import json
from typing import Dict, List, Optional, Any
from carrier_matcher import match_carrier, load_master_data, CarrierMatcher

class SCACClient:
    """
    Client for SCAC matching functionality.
    
    Can work in two modes:
    1. Direct mode: Uses the carrier_matcher module directly
    2. API mode: Connects to the SCAC API server
    """
    
    def __init__(self, api_url: Optional[str] = None, use_api: bool = False):
        """
        Initialize the SCAC client.
        
        Args:
            api_url: URL of the SCAC API server (e.g., "http://localhost:5000")
            use_api: Whether to use API mode or direct mode
        """
        self.api_url = api_url
        self.use_api = use_api
        self.master_data = None
        self.matcher = None
        
        if not use_api:
            # Direct mode - load master data locally
            self.master_data = load_master_data()
            self.matcher = CarrierMatcher()
    
    def match_carrier(self, carrier_name: str, include_validation: bool = True) -> Dict[str, Any]:
        """
        Match a carrier name to SCAC code.
        
        Args:
            carrier_name: The carrier name to match
            include_validation: Whether to include validation data
            
        Returns:
            Matching result with SCAC code and validation data
        """
        if self.use_api:
            return self._match_carrier_api(carrier_name, include_validation)
        else:
            return match_carrier(carrier_name, self.master_data)
    
    def batch_match(self, carrier_names: List[str], include_validation: bool = True) -> Dict[str, Any]:
        """
        Match multiple carrier names to SCAC codes.
        
        Args:
            carrier_names: List of carrier names to match
            include_validation: Whether to include validation data
            
        Returns:
            Batch matching results with summary
        """
        if self.use_api:
            return self._batch_match_api(carrier_names, include_validation)
        else:
            results = []
            for carrier_name in carrier_names:
                result = match_carrier(carrier_name, self.master_data)
                results.append(result)
            
            # Generate summary
            summary = {
                "total_processed": len(results),
                "matches": sum(1 for r in results if r["result"] == "match"),
                "ambiguous": sum(1 for r in results if r["result"] == "ambiguous"),
                "no_matches": sum(1 for r in results if r["result"] == "no_match")
            }
            
            return {
                "results": results,
                "summary": summary
            }
    
    def search_carriers(self, query: str, limit: int = 10) -> Dict[str, Any]:
        """
        Search for carriers by name or SCAC code.
        
        Args:
            query: Search query
            limit: Maximum number of results
            
        Returns:
            Search results
        """
        if self.use_api:
            return self._search_carriers_api(query, limit)
        else:
            # Direct search in master data
            matches = []
            query_lower = query.lower()
            
            for record in self.master_data:
                if (query_lower in record.get('SCAC', '').lower() or
                    query_lower in record.get('Name', '').lower() or
                    query_lower in record.get('Shipping Lines Name', '').lower()):
                    
                    matches.append(record)
                    
                    if len(matches) >= limit:
                        break
            
            return {
                "matches": matches,
                "total": len(matches),
                "query": query
            }
    
    def get_stats(self) -> Dict[str, Any]:
        """Get client statistics."""
        if self.use_api:
            return self._get_stats_api()
        else:
            return {
                "total_records": len(self.master_data) if self.master_data else 0,
                "mode": "direct",
                "matcher_available": self.matcher is not None
            }
    
    def _match_carrier_api(self, carrier_name: str, include_validation: bool) -> Dict[str, Any]:
        """Match carrier using API."""
        try:
            response = requests.post(
                f"{self.api_url}/match",
                json={
                    "carrier_name": carrier_name,
                    "include_validation": include_validation
                },
                timeout=30
            )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            return {
                "error": f"API request failed: {str(e)}",
                "result": "error"
            }
    
    def _batch_match_api(self, carrier_names: List[str], include_validation: bool) -> Dict[str, Any]:
        """Batch match using API."""
        try:
            response = requests.post(
                f"{self.api_url}/batch_match",
                json={
                    "carrier_names": carrier_names,
                    "include_validation": include_validation
                },
                timeout=60
            )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            return {
                "error": f"API request failed: {str(e)}",
                "results": []
            }
    
    def _search_carriers_api(self, query: str, limit: int) -> Dict[str, Any]:
        """Search carriers using API."""
        try:
            response = requests.get(
                f"{self.api_url}/search",
                params={"q": query, "limit": limit},
                timeout=30
            )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            return {
                "error": f"API request failed: {str(e)}",
                "matches": []
            }
    
    def _get_stats_api(self) -> Dict[str, Any]:
        """Get stats using API."""
        try:
            response = requests.get(f"{self.api_url}/stats", timeout=10)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            return {
                "error": f"API request failed: {str(e)}"
            }

# Convenience functions for direct usage
def match_scac(carrier_name: str, include_validation: bool = True) -> Dict[str, Any]:
    """
    Convenience function to match a carrier name to SCAC code.
    
    Args:
        carrier_name: The carrier name to match
        include_validation: Whether to include validation data
        
    Returns:
        Matching result with SCAC code
    """
    client = SCACClient()
    return client.match_carrier(carrier_name, include_validation)

def batch_match_scac(carrier_names: List[str], include_validation: bool = True) -> Dict[str, Any]:
    """
    Convenience function to match multiple carrier names.
    
    Args:
        carrier_names: List of carrier names to match
        include_validation: Whether to include validation data
        
    Returns:
        Batch matching results
    """
    client = SCACClient()
    return client.batch_match(carrier_names, include_validation)

def search_scac(query: str, limit: int = 10) -> Dict[str, Any]:
    """
    Convenience function to search for carriers.
    
    Args:
        query: Search query
        limit: Maximum number of results
        
    Returns:
        Search results
    """
    client = SCACClient()
    return client.search_carriers(query, limit)

# Example usage
if __name__ == "__main__":
    print("SCAC Client Library Demo")
    print("=" * 40)
    
    # Direct mode usage
    print("1. Direct mode (local):")
    client = SCACClient()
    
    # Single match
    result = client.match_carrier("MSC")
    print(f"MSC -> {result.get('chosen_scac', 'N/A')} (confidence: {result.get('validation', {}).get('confidence', 'N/A')})")
    
    # Batch match
    batch_result = client.batch_match(["MSC", "Maersk", "COSCO"])
    print(f"Batch results: {batch_result['summary']}")
    
    # Search
    search_result = client.search_carriers("MSC")
    print(f"Search 'MSC': {len(search_result['matches'])} matches")
    
    print("\n2. Convenience functions:")
    # Using convenience functions
    result = match_scac("HAPAG-LLOYD (THAILAND) LTD.")
    print(f"HAPAG-LLOYD -> {result.get('chosen_scac', 'N/A')}")
    
    print("\n3. API mode (if server is running):")
    # API mode usage (uncomment if API server is running)
    # api_client = SCACClient(api_url="http://localhost:5000", use_api=True)
    # api_result = api_client.match_carrier("MSC")
    # print(f"API result: {api_result}")
