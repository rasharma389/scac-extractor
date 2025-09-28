#!/usr/bin/env python3
"""
Multi-Validation System Demo for Carrier Matching Agent

This script demonstrates the comprehensive validation system that checks
SCAC code accuracy on each run.
"""

from carrier_matcher import match_carrier, CarrierMatcher

def test_validation_system():
    """Test the multi-validation system with sample carriers."""
    
    # Test cases from missing_scac file
    test_cases = [
        'COSCO SHIPPING Lines (Singapore) Pte Ltd',
        'HAPAG-LLOYD (THAILAND) LTD.',
        'Maersk Bangkok',
        'OCEAN NETWORK EXPRESS (SINGAPORE) PTE. LTD.',
        'YANG MING LINE (THAILAND) CO., LTD',
        'SINOTRANS TIANJIN CONTAINER COMPANY'
    ]
    
    print('MULTI-VALIDATION SYSTEM DEMONSTRATION')
    print('=' * 70)
    print('Format: carrier name → SCAC code (confidence: level, score: X.XXX)')
    print('=' * 70)
    
    results = []
    for carrier in test_cases:
        try:
            result = match_carrier(carrier)
            if result and result['result'] == 'match':
                results.append(result)
                validation = result.get('validation', {})
                confidence = validation.get('confidence', 'unknown')
                is_valid = validation.get('is_valid', False)
                validation_score = validation.get('validation_score', 0.0)
                
                status = '✅' if is_valid else '❌'
                print(f'{status} {carrier:45} → {result["chosen_scac"]:6} (confidence: {confidence}, score: {validation_score:.3f})')
                
                # Show validation details
                if validation.get('checks_passed'):
                    print(f'    ✅ Passed: {", ".join(validation["checks_passed"][:2])}...')
                
                if validation.get('warnings'):
                    print(f'    ⚠️  Warnings: {validation["warnings"]}')
            else:
                print(f'❌ {carrier:45} → NO MATCH')
        except Exception as e:
            print(f'❌ {carrier:45} → ERROR: {e}')
    
    print('\n' + '=' * 70)
    print('VALIDATION SUMMARY:')
    print('=' * 70)
    
    # Generate comprehensive validation report
    matcher = CarrierMatcher()
    report = matcher.generate_validation_report(results)
    
    print(f'Total carriers tested: {len(test_cases)}')
    print(f'Successful matches: {report["valid_matches"]} ({report["valid_matches"]/len(test_cases)*100:.1f}%)')
    print(f'Invalid matches: {report["invalid_matches"]} ({report["invalid_matches"]/len(test_cases)*100:.1f}%)')
    
    if report.get('average_validation_score'):
        print(f'Average validation score: {report["average_validation_score"]:.3f}')
        print(f'Validation score range: {report.get("min_validation_score", 0):.3f} - {report.get("max_validation_score", 0):.3f}')
    
    print('\nConfidence distribution:')
    for conf, count in report['confidence_distribution'].items():
        if count > 0:
            print(f'  {conf}: {count} matches ({count/len(test_cases)*100:.1f}%)')
    
    if report['recommendations']:
        print('\nRecommendations:')
        for rec in report['recommendations']:
            print(f'  - {rec}')
    
    print('\n' + '=' * 70)
    print('VALIDATION CHECKS PERFORMED:')
    print('=' * 70)
    print('1. SCAC Code Format Validation (4 uppercase letters)')
    print('2. Input Contains SCAC Code Check')
    print('3. Name Similarity Validation (Jaro-Winkler)')
    print('4. Core Word Overlap Analysis')
    print('5. Matching Score Threshold Validation')
    print('6. Company Name Consistency Check')
    print('\nEach match is validated with confidence levels:')
    print('- very_high: 90-100% validation score')
    print('- high: 80-89% validation score')
    print('- medium: 60-79% validation score')
    print('- low: <60% validation score (flagged for review)')

if __name__ == "__main__":
    test_validation_system()
