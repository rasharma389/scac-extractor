#!/usr/bin/env python3
"""
Example usage of the Carrier Matching Agent.

This demonstrates how to use the carrier_matcher module to match
free-form carrier names to master shipping records.
"""

import json
from carrier_matcher import match_carrier, load_master_data

def main():
    # Load real SCAC master data
    print("Loading SCAC master data...")
    master_data = load_master_data()
    
    if not master_data:
        print("❌ Could not load SCAC.json. Please ensure the file exists in the current directory.")
        return
    
    # Example inputs to match (expanded with real carriers from SCAC data)
    test_cases = [
        "MSC",
        "MSCU", 
        "Mediterranean Shipping",
        "Maersk Line",
        "MAEU",
        "Hapag",
        "HLCU",
        "COSCO Shipping",
        "cosco",
        "COSU",
        "ONE",
        "Ocean Network",
        "CMA CGM",
        "CMAU",
        "Evergreen Line",
        "EGLV",
        "APL",
        "APLU",
        "Yang Ming",
        "YMLU",
        "HMM",
        "HLCU",
        "OOCL",
        "OOLU",
        "ZIM",
        "ZIMU",
        "AML",  # Alaska Marine Lines
        "AKMR",
        "Arkas",  # Arkas Container Transport
        "ARKU",
        "Unknown Shipping Co",
        "Test Carrier"
    ]
    
    print("Carrier Matching Agent - Example Usage")
    print("=" * 60)
    print(f"Testing with {len(master_data)} real SCAC records")
    print("=" * 60)
    
    for carrier_input in test_cases:
        print(f"\n🔍 Input: '{carrier_input}'")
        
        # Perform the match (master_data is now loaded automatically)
        result = match_carrier(carrier_input)
        
        # Display results based on match type
        if result["result"] == "match":
            print(f"✅ MATCH: {result['chosen_scac']}")
            print(f"   📊 Score: {result['best_score']:.3f}")
            print(f"   🏢 Company: {result['master_record']['Shipping Lines Name']}")
            print(f"   💡 Reasoning: {result['reasoning']}")
            
        elif result["result"] == "ambiguous":
            print(f"⚠️  AMBIGUOUS (top score: {result['best_score']:.3f})")
            print(f"   💡 Reasoning: {result['reasoning']}")
            print("   📋 Alternatives:")
            for i, alt in enumerate(result['alternatives'], 1):
                print(f"      {i}. {alt['SCAC']} - {alt['Name']} ({alt['score']:.3f})")
                
        else:  # no_match
            print(f"❌ NO MATCH (score: {result['best_score']:.3f})")
            print(f"   💡 Reasoning: {result['reasoning']}")
        
        print("-" * 50)

def load_from_json_file(filename: str):
    """
    Example of loading master data from a JSON file.
    Note: Use load_master_data() from carrier_matcher for better error handling.
    """
    try:
        with open(filename, 'r', encoding='utf-8') as f:
            master_data = json.load(f)
        print(f"✅ Loaded {len(master_data)} records from {filename}")
        return master_data
    except FileNotFoundError:
        print(f"❌ File {filename} not found")
        return []
    except json.JSONDecodeError as e:
        print(f"❌ Invalid JSON in {filename}: {e}")
        return []

def save_results_to_json(results: list, filename: str):
    """
    Example of saving matching results to a JSON file.
    """
    try:
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2, ensure_ascii=False)
        print(f"✅ Saved {len(results)} results to {filename}")
    except Exception as e:
        print(f"❌ Error saving to {filename}: {e}")

if __name__ == "__main__":
    main()
    
    # Example of batch processing
    print("\n" + "=" * 60)
    print("BATCH PROCESSING EXAMPLE")
    print("=" * 60)
    
    # Load master data using the built-in function
    master_data = load_master_data("SCAC.json")
    
    # Process multiple inputs
    batch_inputs = ["MSC", "Maersk", "Hapag-Lloyd", "COSCO", "APL", "Unknown"]
    batch_results = []
    
    for input_text in batch_inputs:
        result = match_carrier(input_text, master_data)
        batch_results.append(result)
    
    # Save batch results
    save_results_to_json(batch_results, "matching_results.json")
    
    print("💡 Usage tips:")
    print("1. The system automatically loads SCAC.json if you don't specify master_data")
    print("2. Use match_carrier('carrier_name') for simple matching")
    print("3. Use match_carrier('carrier_name', custom_data) for custom datasets")
    print("4. All results follow the same JSON schema for consistency")
