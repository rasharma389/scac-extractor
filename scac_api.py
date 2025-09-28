#!/usr/bin/env python3
"""
SCAC Matching API Server

A Flask-based REST API for the Carrier Matching Agent.
Provides HTTP endpoints to find SCAC codes from carrier names.
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
import json
import os
from carrier_matcher import match_carrier, load_master_data, CarrierMatcher

# Initialize Flask app
app = Flask(__name__)
CORS(app)  # Enable CORS for cross-origin requests

# Global variables
master_data = None
matcher = None

def initialize_app():
    """Initialize the application with master data."""
    global master_data, matcher
    
    try:
        # Load master data
        master_data = load_master_data()
        matcher = CarrierMatcher()
        
        if not master_data:
            raise Exception("Failed to load master SCAC data")
        
        print(f"✅ API initialized with {len(master_data)} SCAC records")
        return True
    except Exception as e:
        print(f"❌ Failed to initialize API: {e}")
        return False

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint."""
    return jsonify({
        "status": "healthy",
        "service": "SCAC Matching API",
        "records_loaded": len(master_data) if master_data else 0
    })

@app.route('/match', methods=['POST'])
def match_carrier_api():
    """
    Match a carrier name to SCAC code.
    
    Request body:
    {
        "carrier_name": "MSC",
        "include_validation": true
    }
    
    Response:
    {
        "result": "match",
        "input": "MSC",
        "chosen_scac": "MSCU",
        "master_record": {...},
        "validation": {...}
    }
    """
    try:
        # Get request data
        data = request.get_json()
        
        if not data or 'carrier_name' not in data:
            return jsonify({
                "error": "Missing 'carrier_name' in request body"
            }), 400
        
        carrier_name = data['carrier_name'].strip()
        include_validation = data.get('include_validation', True)
        
        if not carrier_name:
            return jsonify({
                "error": "Carrier name cannot be empty"
            }), 400
        
        # Perform matching
        result = match_carrier(carrier_name, master_data)
        
        # Prepare response
        response = {
            "result": result["result"],
            "input": result["input"],
            "best_score": result["best_score"],
            "chosen_scac": result["chosen_scac"],
            "reasoning": result["reasoning"]
        }
        
        # Add master record if match found
        if result["master_record"]:
            response["master_record"] = result["master_record"]
        
        # Add alternatives if ambiguous
        if result["alternatives"]:
            response["alternatives"] = result["alternatives"]
        
        # Add validation data if requested
        if include_validation and "validation" in result:
            response["validation"] = result["validation"]
        
        return jsonify(response)
        
    except Exception as e:
        return jsonify({
            "error": f"Internal server error: {str(e)}"
        }), 500

@app.route('/batch_match', methods=['POST'])
def batch_match_api():
    """
    Match multiple carrier names to SCAC codes.
    
    Request body:
    {
        "carrier_names": ["MSC", "Maersk", "COSCO"],
        "include_validation": true
    }
    
    Response:
    {
        "results": [...],
        "summary": {...}
    }
    """
    try:
        # Get request data
        data = request.get_json()
        
        if not data or 'carrier_names' not in data:
            return jsonify({
                "error": "Missing 'carrier_names' in request body"
            }), 400
        
        carrier_names = data['carrier_names']
        include_validation = data.get('include_validation', True)
        
        if not isinstance(carrier_names, list):
            return jsonify({
                "error": "'carrier_names' must be a list"
            }), 400
        
        # Process each carrier
        results = []
        for carrier_name in carrier_names:
            if carrier_name and carrier_name.strip():
                result = match_carrier(carrier_name.strip(), master_data)
                results.append(result)
        
        # Generate summary
        summary = {
            "total_processed": len(results),
            "matches": sum(1 for r in results if r["result"] == "match"),
            "ambiguous": sum(1 for r in results if r["result"] == "ambiguous"),
            "no_matches": sum(1 for r in results if r["result"] == "no_match")
        }
        
        # Add validation summary if requested
        if include_validation:
            validation_results = [r for r in results if r.get("result") == "match" and "validation" in r]
            if validation_results:
                matcher = CarrierMatcher()
                validation_report = matcher.generate_validation_report(validation_results)
                summary["validation"] = validation_report
        
        return jsonify({
            "results": results,
            "summary": summary
        })
        
    except Exception as e:
        return jsonify({
            "error": f"Internal server error: {str(e)}"
        }), 500

@app.route('/search', methods=['GET'])
def search_carriers_api():
    """
    Search for carriers by name or SCAC code.
    
    Query parameters:
    - q: search query
    - limit: maximum results (default: 10)
    
    Response:
    {
        "matches": [...],
        "total": 10
    }
    """
    try:
        query = request.args.get('q', '').strip()
        limit = int(request.args.get('limit', 10))
        
        if not query:
            return jsonify({
                "error": "Missing 'q' query parameter"
            }), 400
        
        # Search in master data
        matches = []
        query_lower = query.lower()
        
        for record in master_data:
            # Search in SCAC, Name, and Shipping Lines Name
            if (query_lower in record.get('SCAC', '').lower() or
                query_lower in record.get('Name', '').lower() or
                query_lower in record.get('Shipping Lines Name', '').lower()):
                
                matches.append(record)
                
                if len(matches) >= limit:
                    break
        
        return jsonify({
            "matches": matches,
            "total": len(matches),
            "query": query
        })
        
    except Exception as e:
        return jsonify({
            "error": f"Internal server error: {str(e)}"
        }), 500

@app.route('/stats', methods=['GET'])
def get_stats():
    """Get API statistics."""
    try:
        return jsonify({
            "total_records": len(master_data) if master_data else 0,
            "service_status": "running",
            "endpoints": [
                "GET /health - Health check",
                "POST /match - Match single carrier",
                "POST /batch_match - Match multiple carriers",
                "GET /search - Search carriers",
                "GET /stats - Get statistics"
            ]
        })
    except Exception as e:
        return jsonify({
            "error": f"Internal server error: {str(e)}"
        }), 500

@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors."""
    return jsonify({
        "error": "Endpoint not found",
        "available_endpoints": [
            "/health",
            "/match",
            "/batch_match", 
            "/search",
            "/stats"
        ]
    }), 404

@app.errorhandler(405)
def method_not_allowed(error):
    """Handle 405 errors."""
    return jsonify({
        "error": "Method not allowed"
    }), 405

if __name__ == '__main__':
    # Initialize the application
    if initialize_app():
        print("🚀 Starting SCAC Matching API Server...")
        print("📚 Available endpoints:")
        print("  GET  /health       - Health check")
        print("  POST /match        - Match single carrier")
        print("  POST /batch_match  - Match multiple carriers")
        print("  GET  /search       - Search carriers")
        print("  GET  /stats        - Get statistics")
        print("\n🌐 Server will be available at: http://localhost:5000")
        
        # Run the Flask app
        app.run(host='0.0.0.0', port=5001, debug=True)
    else:
        print("❌ Failed to initialize API server")
        exit(1)
