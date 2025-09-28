#!/usr/bin/env python3
"""
SCAC API Usage Examples

This script demonstrates how to use the SCAC matching functionality
both as a module and via API calls.
"""

import requests
import json
from scac_client import SCACClient, match_scac, batch_match_scac, search_scac

def demo_direct_usage():
    """Demonstrate direct module usage."""
    print("=" * 60)
    print("DIRECT MODULE USAGE")
    print("=" * 60)
    
    # Method 1: Using convenience functions
    print("1. Using convenience functions:")
    result = match_scac("MSC")
    print(f"   MSC -> {result.get('chosen_scac', 'N/A')} (confidence: {result.get('validation', {}).get('confidence', 'N/A')})")
    
    # Method 2: Using SCACClient class
    print("\n2. Using SCACClient class:")
    client = SCACClient()
    
    # Single match
    result = client.match_carrier("HAPAG-LLOYD (THAILAND) LTD.")
    print(f"   HAPAG-LLOYD -> {result.get('chosen_scac', 'N/A')} (score: {result.get('best_score', 0):.3f})")
    
    # Batch match
    carriers = ["MSC", "Maersk", "COSCO", "YANG MING"]
    batch_result = client.batch_match(carriers)
    print(f"\n   Batch match results:")
    for i, result in enumerate(batch_result['results']):
        carrier = carriers[i]
        scac = result.get('chosen_scac', 'N/A')
        print(f"     {carrier} -> {scac}")
    
    # Search
    search_result = client.search_carriers("MSC")
    print(f"\n   Search 'MSC': {len(search_result['matches'])} matches found")

def demo_api_usage():
    """Demonstrate API usage."""
    print("\n" + "=" * 60)
    print("API USAGE")
    print("=" * 60)
    
    api_url = "http://localhost:5000"
    
    try:
        # Test API health
        response = requests.get(f"{api_url}/health", timeout=5)
        if response.status_code == 200:
            print("✅ API server is running")
        else:
            print("❌ API server is not responding")
            return
    except requests.exceptions.RequestException:
        print("❌ API server is not running. Start it with: python3 scac_api.py")
        return
    
    # Method 1: Using SCACClient with API mode
    print("\n1. Using SCACClient with API mode:")
    api_client = SCACClient(api_url=api_url, use_api=True)
    
    result = api_client.match_carrier("MSC")
    print(f"   MSC -> {result.get('chosen_scac', 'N/A')} (confidence: {result.get('validation', {}).get('confidence', 'N/A')})")
    
    # Method 2: Direct API calls
    print("\n2. Direct API calls:")
    
    # Single match
    response = requests.post(f"{api_url}/match", json={
        "carrier_name": "HAPAG-LLOYD (THAILAND) LTD.",
        "include_validation": True
    })
    
    if response.status_code == 200:
        result = response.json()
        print(f"   HAPAG-LLOYD -> {result.get('chosen_scac', 'N/A')} (score: {result.get('best_score', 0):.3f})")
    
    # Batch match
    response = requests.post(f"{api_url}/batch_match", json={
        "carrier_names": ["MSC", "Maersk", "COSCO"],
        "include_validation": True
    })
    
    if response.status_code == 200:
        result = response.json()
        print(f"\n   Batch match summary: {result['summary']}")
    
    # Search
    response = requests.get(f"{api_url}/search", params={"q": "MSC", "limit": 5})
    
    if response.status_code == 200:
        result = response.json()
        print(f"\n   Search 'MSC': {len(result['matches'])} matches found")

def demo_curl_examples():
    """Show curl examples for API usage."""
    print("\n" + "=" * 60)
    print("CURL EXAMPLES")
    print("=" * 60)
    
    print("1. Health check:")
    print("   curl -X GET http://localhost:5000/health")
    
    print("\n2. Match single carrier:")
    print("   curl -X POST http://localhost:5000/match \\")
    print("        -H 'Content-Type: application/json' \\")
    print("        -d '{\"carrier_name\": \"MSC\", \"include_validation\": true}'")
    
    print("\n3. Batch match:")
    print("   curl -X POST http://localhost:5000/batch_match \\")
    print("        -H 'Content-Type: application/json' \\")
    print("        -d '{\"carrier_names\": [\"MSC\", \"Maersk\", \"COSCO\"]}'")
    
    print("\n4. Search carriers:")
    print("   curl -X GET 'http://localhost:5000/search?q=MSC&limit=10'")
    
    print("\n5. Get statistics:")
    print("   curl -X GET http://localhost:5000/stats")

def demo_integration_examples():
    """Show integration examples for different use cases."""
    print("\n" + "=" * 60)
    print("INTEGRATION EXAMPLES")
    print("=" * 60)
    
    print("1. Python module integration:")
    print("""
   from scac_client import match_scac
   
   # In your application
   def process_carrier_name(carrier_name):
       result = match_scac(carrier_name)
       if result['result'] == 'match':
           return result['chosen_scac']
       return None
   """)
    
    print("2. API integration (Python):")
    print("""
   import requests
   
   def get_scac_code(carrier_name):
       response = requests.post('http://localhost:5000/match', 
                               json={'carrier_name': carrier_name})
       if response.status_code == 200:
           result = response.json()
           return result.get('chosen_scac')
       return None
   """)
    
    print("3. API integration (JavaScript/Node.js):")
    print("""
   const axios = require('axios');
   
   async function getSCACCode(carrierName) {
       try {
           const response = await axios.post('http://localhost:5000/match', {
               carrier_name: carrierName
           });
           return response.data.chosen_scac;
       } catch (error) {
           console.error('Error:', error);
           return null;
       }
   }
   """)
    
    print("4. API integration (cURL/Bash):")
    print("""
   #!/bin/bash
   get_scac_code() {
       local carrier_name="$1"
       curl -s -X POST http://localhost:5000/match \\
            -H 'Content-Type: application/json' \\
            -d "{\\"carrier_name\\": \\"$carrier_name\\"}" | \\
            jq -r '.chosen_scac'
   }
   
   # Usage
   scac=$(get_scac_code "MSC")
   echo "SCAC code: $scac"
   """)

if __name__ == "__main__":
    print("SCAC MATCHING - USAGE EXAMPLES")
    print("=" * 60)
    
    # Demo direct usage
    demo_direct_usage()
    
    # Demo API usage
    demo_api_usage()
    
    # Show curl examples
    demo_curl_examples()
    
    # Show integration examples
    demo_integration_examples()
    
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    print("✅ Module usage: Import and use directly in Python")
    print("✅ API usage: HTTP REST API for any language")
    print("✅ Client library: Easy integration with SCACClient")
    print("✅ Convenience functions: Simple one-liner functions")
    print("✅ Batch processing: Handle multiple carriers at once")
    print("✅ Validation: Built-in quality checks and confidence scoring")
    print("✅ Search: Find carriers by name or SCAC code")
    print("\n🚀 Start API server: python3 scac_api.py")
    print("📚 Use as module: from scac_client import match_scac")
