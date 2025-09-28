#!/usr/bin/env python3
"""
Command Line Interface for the Carrier Matching Agent.

This provides an interactive way to test carrier matching with the SCAC dataset.
"""

import json
import sys
from carrier_matcher import match_carrier, load_master_data


def print_result(result):
    """Print a formatted result."""
    input_text = result["input"]
    
    if result["result"] == "match":
        print(f"✅ MATCH: '{input_text}' → {result['chosen_scac']}")
        print(f"   📊 Score: {result['best_score']:.3f}")
        print(f"   🏢 Company: {result['master_record']['Shipping Lines Name']}")
        print(f"   💡 Reasoning: {result['reasoning']}")
        
    elif result["result"] == "ambiguous":
        print(f"⚠️  AMBIGUOUS: '{input_text}' (top score: {result['best_score']:.3f})")
        print(f"   💡 Reasoning: {result['reasoning']}")
        print("   📋 Alternatives:")
        for i, alt in enumerate(result['alternatives'], 1):
            print(f"      {i}. {alt['SCAC']} - {alt['Name']} ({alt['score']:.3f})")
            print(f"         {alt['Shipping Lines Name']}")
            
    else:  # no_match
        print(f"❌ NO MATCH: '{input_text}' (score: {result['best_score']:.3f})")
        print(f"   💡 Reasoning: {result['reasoning']}")


def interactive_mode():
    """Run in interactive mode."""
    print("🚢 Carrier Matching Agent - Interactive Mode")
    print("=" * 50)
    
    # Load master data
    print("Loading SCAC master data...")
    master_data = load_master_data()
    
    if not master_data:
        print("❌ Could not load SCAC.json. Please ensure the file exists.")
        return
    
    print(f"✅ Loaded {len(master_data)} records")
    print("\nCommands:")
    print("  - Enter a carrier name to match")
    print("  - 'help' for more commands")
    print("  - 'quit' or 'exit' to stop")
    print("-" * 50)
    
    while True:
        try:
            user_input = input("\n🔍 Enter carrier name: ").strip()
            
            if not user_input:
                continue
                
            if user_input.lower() in ['quit', 'exit', 'q']:
                print("👋 Goodbye!")
                break
                
            elif user_input.lower() == 'help':
                print("\n📖 Available commands:")
                print("  - Enter any carrier name (e.g., 'MSC', 'Maersk', 'APL')")
                print("  - Enter SCAC codes (e.g., 'MSCU', 'MAEU')")
                print("  - Try partial names (e.g., 'Mediterranean', 'Hapag')")
                print("  - 'stats' - show dataset statistics")
                print("  - 'examples' - show example inputs")
                print("  - 'quit' or 'exit' - stop the program")
                continue
                
            elif user_input.lower() == 'stats':
                print(f"\n📊 Dataset Statistics:")
                print(f"   Total records: {len(master_data)}")
                
                # Count by first letter
                first_letters = {}
                for record in master_data:
                    name = record.get('Name', '')
                    if name:
                        first_letter = name[0].upper()
                        first_letters[first_letter] = first_letters.get(first_letter, 0) + 1
                
                print("   Records by first letter (top 10):")
                for letter, count in sorted(first_letters.items(), key=lambda x: x[1], reverse=True)[:10]:
                    print(f"     {letter}: {count}")
                continue
                
            elif user_input.lower() == 'examples':
                print("\n💡 Example inputs to try:")
                examples = ["MSC", "MSCU", "Maersk", "MAEU", "Hapag", "HLCU", "COSCO", "APL", "APLU", "ONE", "Yang Ming", "Arkas", "AML"]
                print("   " + ", ".join(examples))
                continue
            
            # Perform the match
            result = match_carrier(user_input, master_data)
            print_result(result)
            
        except KeyboardInterrupt:
            print("\n👋 Goodbye!")
            break
        except Exception as e:
            print(f"❌ Error: {e}")


def batch_mode(inputs):
    """Run in batch mode with provided inputs."""
    print("🚢 Carrier Matching Agent - Batch Mode")
    print("=" * 50)
    
    # Load master data
    master_data = load_master_data()
    
    if not master_data:
        print("❌ Could not load SCAC.json")
        return
    
    print(f"Processing {len(inputs)} inputs...")
    print("-" * 50)
    
    results = []
    for i, input_text in enumerate(inputs, 1):
        print(f"\n[{i}/{len(inputs)}] ", end="")
        result = match_carrier(input_text, master_data)
        results.append(result)
        print_result(result)
    
    # Save results
    output_file = "batch_results.json"
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print(f"\n💾 Results saved to {output_file}")


def main():
    """Main entry point."""
    if len(sys.argv) > 1:
        # Batch mode with command line arguments
        inputs = sys.argv[1:]
        batch_mode(inputs)
    else:
        # Interactive mode
        interactive_mode()


if __name__ == "__main__":
    main()
