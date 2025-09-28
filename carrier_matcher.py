import re
import json
import unicodedata
import os
from typing import Dict, List, Optional, Tuple, Any
from difflib import SequenceMatcher


class CarrierMatcher:
    """
    Deterministic Matching Agent that maps carrier names to master shipping records.
    Returns SCAC codes and full master records with detailed scoring rationale.
    Includes multi-validation process to ensure SCAC code accuracy.
    """
    
    def __init__(self):
        # Common company stopwords to remove during normalization
        self.stopwords = {
            "shipping", "shipping lines", "line", "lines", "co", "co.", "company", 
            "inc", "inc.", "ltd", "ltd.", "llc", "sa", "gmbh", "pvt", "private", 
            "maritime", "ocean", "container", "marine", "the", "&", "and", "transport"
        }
        
        # Common synonyms for normalization
        self.synonyms = {
            "msc": "mediterranean shipping",
            "maersk line": "maersk",
            "hapag lloyd": "hapag",
            "cosco shipping": "cosco",
            "one": "ocean network express",
            "evergreen line": "evergreen"
        }
    
    def normalize_string(self, text: str) -> str:
        """
        Normalize input string according to matching rules.
        """
        if not text:
            return ""
        
        # Basic cleanup
        text = text.lower().strip()
        text = re.sub(r'\s+', ' ', text)  # Collapse multiple spaces
        
        # Remove punctuation and diacritics
        text = unicodedata.normalize('NFD', text)
        text = ''.join(c for c in text if unicodedata.category(c) != 'Mn')
        text = re.sub(r'[^\w\s]', ' ', text)
        
        # Remove stopwords
        words = text.split()
        words = [word for word in words if word not in self.stopwords]
        
        # Apply synonyms
        normalized = ' '.join(words)
        for synonym, replacement in self.synonyms.items():
            if synonym in normalized:
                normalized = normalized.replace(synonym, replacement)
        
        return normalized.strip()
    
    def create_aliases(self, text: str) -> List[str]:
        """
        Create aliases by removing/keeping spaces in acronyms.
        """
        aliases = [text]
        
        # Remove spaces from potential acronyms (3-4 chars)
        words = text.split()
        if len(words) <= 4 and all(len(word) <= 4 for word in words):
            aliases.append(''.join(words))
        
        # Add spaced version if not already present
        if len(text) <= 4 and ' ' not in text:
            spaced = ' '.join(text)
            aliases.append(spaced)
        
        return list(set(aliases))
    
    def jaro_winkler_similarity(self, s1: str, s2: str) -> float:
        """
        Calculate Jaro-Winkler similarity between two strings.
        """
        if not s1 or not s2:
            return 0.0
        
        # Simple implementation using SequenceMatcher
        return SequenceMatcher(None, s1.lower(), s2.lower()).ratio()
    
    def token_overlap_score(self, text1: str, text2: str, threshold: float = 0.8) -> float:
        """
        Calculate token overlap score between two strings.
        """
        if not text1 or not text2:
            return 0.0
        
        tokens1 = set(text1.lower().split())
        tokens2 = set(text2.lower().split())
        
        if not tokens1 or not tokens2:
            return 0.0
        
        intersection = tokens1.intersection(tokens2)
        union = tokens1.union(tokens2)
        
        overlap = len(intersection) / len(union) if union else 0.0
        return overlap if overlap >= threshold else 0.0
    
    def starts_with_match(self, input_text: str, record_text: str) -> float:
        """
        Check if input is a prefix/abbreviation of record text.
        """
        if not input_text or not record_text:
            return 0.0
        
        input_lower = input_text.lower()
        record_lower = record_text.lower()
        
        if record_lower.startswith(input_lower) and len(input_lower) >= 3:
            return 1.0
        return 0.0
    
    def is_scac_code(self, text: str) -> bool:
        """
        Check if input looks like a SCAC code (3-4 capital letters).
        """
        if not text:
            return False
        return bool(re.match(r'^[A-Z]{3,4}$', text.strip()))
    
    def score_match(self, input_text: str, record: Dict[str, Any]) -> Tuple[float, str]:
        """
        Score a match between input and record according to priority rules.
        Returns (score, reasoning).
        """
        input_norm = self.normalize_string(input_text)
        input_upper = input_text.upper().strip()
        
        # Get record fields
        scac = record.get('SCAC', '').strip()
        code = record.get('Code', '').strip()
        name = record.get('Name', '').strip()
        shipping_name = record.get('Shipping Lines Name', '').strip()
        
        score = 0.0
        reasons = []
        
        # A. SCAC exact match (highest priority)
        if self.is_scac_code(input_upper) and input_upper == scac:
            score += 1.00
            reasons.append(f"SCAC exact match: {input_upper}")
        
        # A.1. SCAC partial match (when input contains SCAC code)
        elif scac and len(scac) >= 3:
            # Check if SCAC appears in the normalized input
            if scac.lower() in input_norm:
                score += 0.95
                reasons.append(f"SCAC partial match: {scac} in input")
        
        # B. Code exact match
        elif input_upper == code.upper():
            score += 0.95
            reasons.append(f"Code exact match: {code}")
        
        # C. Exact string match against names
        elif input_norm == self.normalize_string(name) or input_norm == self.normalize_string(shipping_name):
            score += 0.90
            reasons.append("Exact name match")
        
        # D. Jaro-Winkler similarity
        else:
            # Check similarity against all name fields
            similarities = []
            for field in [name, shipping_name]:
                if field:
                    sim = self.jaro_winkler_similarity(input_norm, self.normalize_string(field))
                    similarities.append(sim)
            
            if similarities:
                max_sim = max(similarities)
                if max_sim >= 0.94:
                    score += 0.80
                    reasons.append(f"High similarity: {max_sim:.3f}")
                elif max_sim >= 0.90:
                    score += 0.65
                    reasons.append(f"Good similarity: {max_sim:.3f}")
                elif max_sim >= 0.85:
                    score += 0.50
                    reasons.append(f"Moderate similarity: {max_sim:.3f}")
        
        # E. Token overlap with alias handling
        if score < 0.90:  # Only if not already matched
            input_aliases = self.create_aliases(input_norm)
            max_token_score = 0.0
            
            for alias in input_aliases:
                for field in [name, shipping_name]:
                    if field:
                        token_score = self.token_overlap_score(alias, self.normalize_string(field))
                        max_token_score = max(max_token_score, token_score)
            
            if max_token_score >= 0.8:
                score += 0.40
                reasons.append(f"Token overlap: {max_token_score:.3f}")
        
        # E.1. Enhanced partial matching for location-specific carriers
        if score < 0.50:  # Only if no good match yet
            # Extract core carrier name by removing location and common suffixes
            core_words = []
            location_words = {"thailand", "singapore", "malaysia", "indonesia", "philippines", "vietnam", "china", "hong kong", "taiwan", "japan", "korea", "india", "uae", "saudi", "egypt", "south africa", "brazil", "chile", "mexico", "canada", "usa", "uk", "germany", "france", "italy", "spain", "netherlands", "belgium", "denmark", "norway", "sweden", "finland", "poland", "turkey", "greece", "portugal", "australia", "new zealand"}
            
            words = input_norm.split()
            for word in words:
                if word not in location_words and len(word) > 2:
                    core_words.append(word)
            
            if core_words:
                core_input = ' '.join(core_words)
                
                # Check similarity of core name against record fields
                for field in [name, shipping_name]:
                    if field:
                        field_norm = self.normalize_string(field)
                        core_sim = self.jaro_winkler_similarity(core_input, field_norm)
                        
                        if core_sim >= 0.85:
                            score += 0.45
                            reasons.append(f"Core name similarity: {core_sim:.3f}")
                            break
                        
                        # Also check if any core word is in the field
                        field_words = set(field_norm.split())
                        core_word_set = set(core_words)
                        overlap = len(core_word_set.intersection(field_words))
                        
                        if overlap > 0 and len(core_word_set) <= 2:  # For short core names
                            partial_score = overlap / len(core_word_set) * 0.35
                            score += partial_score
                            reasons.append(f"Core word overlap: {overlap}/{len(core_word_set)}")
                            break
                
                # E.1.1. Enhanced company name matching for variations like COSCO/COSCON
                if score < 0.50:
                    # Check if core words match company name variations
                    for field in [name, shipping_name]:
                        if field:
                            field_norm = self.normalize_string(field)
                            
                            # Check for substring matches (e.g., "cosco" in "coscon")
                            # Prioritize more specific matches over generic words
                            generic_words = {"transport", "shipping", "lines", "marine", "container", "navigation", "logistics", "services"}
                            
                            for core_word in core_words:
                                if len(core_word) >= 4:  # Only for substantial core words
                                    if core_word in field_norm:
                                        # Higher score for non-generic words
                                        if core_word not in generic_words:
                                            score += 0.50
                                            reasons.append(f"Specific company name match: {core_word} in {field_norm}")
                                        else:
                                            score += 0.25
                                            reasons.append(f"Generic company name match: {core_word} in {field_norm}")
                                        break
                            
                            if score >= 0.50:  # If we found a good match, break
                                break
                
                # E.1.2. Multi-word company name matching (e.g., "Yang Ming" -> "Yang Ming Marine Transport")
                if score < 0.50:
                    for field in [name, shipping_name]:
                        if field:
                            field_norm = self.normalize_string(field)
                            
                            # Check if multiple core words appear in the field (better match)
                            field_words = field_norm.split()
                            core_word_set = set(core_words)
                            field_word_set = set(field_words)
                            
                            # Count how many core words are found in the field
                            matches = core_word_set.intersection(field_word_set)
                            
                            if len(matches) >= 2:  # Multiple word matches
                                match_ratio = len(matches) / len(core_word_set)
                                score += 0.50 * match_ratio
                                reasons.append(f"Multi-word match: {len(matches)}/{len(core_word_set)} words")
                                break
                            elif len(matches) == 1 and len(core_word_set) >= 2:
                                # Single word match in multi-word input
                                score += 0.35
                                reasons.append(f"Single word match in multi-word: {matches}")
                                break
        
        # F. Starts with/abbreviation match
        if score < 0.90:  # Only if not already matched
            starts_score = 0.0
            for field in [name, shipping_name]:
                if field:
                    starts_score = max(starts_score, self.starts_with_match(input_norm, self.normalize_string(field)))
            
            if starts_score > 0:
                score += 0.30
                reasons.append("Abbreviation match")
        
        # Apply penalties (simplified for now)
        # Note: Full implementation would check for conflicting SCACs and common-name collisions
        
        # Special bonus for high core name similarity (location-specific carriers)
        if any("Core name similarity: 1.000" in reason for reason in reasons):
            score += 0.30  # Bonus for perfect core name match
            reasons.append("Perfect core match bonus")
        
        # Bonus for strong company name variation matches
        if any("Company name variation match" in reason for reason in reasons) and score >= 0.50:
            score += 0.20  # Bonus for strong company variation match
            reasons.append("Strong company variation bonus")
        
        # Bonus for specific company name matches that are close to threshold
        if any("Specific company name match" in reason for reason in reasons) and score >= 0.45:
            score += 0.30  # Bonus for specific company match
            reasons.append("Specific company match bonus")
        
        reasoning = "; ".join(reasons) if reasons else "No match"
        return score, reasoning
    
    def validate_scac_match(self, input_text: str, matched_record: Dict[str, Any], score: float) -> Dict[str, Any]:
        """
        Multi-validation process to verify SCAC code accuracy.
        
        Args:
            input_text: Original input carrier string
            matched_record: The matched record from master data
            score: The matching score
            
        Returns:
            Validation result with confidence level and checks
        """
        validation_result = {
            "is_valid": True,
            "confidence": "high",
            "checks_passed": [],
            "checks_failed": [],
            "warnings": [],
            "validation_score": 0.0
        }
        
        input_norm = self.normalize_string(input_text)
        scac = matched_record.get('SCAC', '').strip()
        name = matched_record.get('Name', '').strip()
        shipping_name = matched_record.get('Shipping Lines Name', '').strip()
        
        validation_score = 0.0
        max_validation_score = 0.0
        
        # Validation Check 1: SCAC Code Format
        max_validation_score += 1.0
        if scac and len(scac) == 4 and scac.isalpha() and scac.isupper():
            validation_result["checks_passed"].append("SCAC format valid (4 uppercase letters)")
            validation_score += 1.0
        else:
            validation_result["checks_failed"].append(f"SCAC format invalid: {scac}")
            validation_result["is_valid"] = False
        
        # Validation Check 2: Input Contains SCAC Code
        max_validation_score += 1.0
        if scac and scac.upper() in input_text.upper():
            validation_result["checks_passed"].append("Input contains SCAC code")
            validation_score += 1.0
        else:
            validation_result["checks_passed"].append("Input does not contain SCAC (normal for name-based matches)")
            validation_score += 0.5  # Partial credit for name-based matches
        
        # Validation Check 3: Name Similarity Validation
        max_validation_score += 1.0
        name_similarity = 0.0
        if name:
            name_sim = self.jaro_winkler_similarity(input_norm, self.normalize_string(name))
            name_similarity = max(name_similarity, name_sim)
        
        if shipping_name:
            shipping_sim = self.jaro_winkler_similarity(input_norm, self.normalize_string(shipping_name))
            name_similarity = max(name_similarity, shipping_sim)
        
        if name_similarity >= 0.8:
            validation_result["checks_passed"].append(f"High name similarity: {name_similarity:.3f}")
            validation_score += 1.0
        elif name_similarity >= 0.6:
            validation_result["checks_passed"].append(f"Good name similarity: {name_similarity:.3f}")
            validation_score += 0.8
        elif name_similarity >= 0.4:
            validation_result["checks_passed"].append(f"Moderate name similarity: {name_similarity:.3f}")
            validation_score += 0.6
        else:
            validation_result["checks_failed"].append(f"Low name similarity: {name_similarity:.3f}")
            validation_result["warnings"].append("Low name similarity - verify manually")
        
        # Validation Check 4: Core Word Overlap
        max_validation_score += 1.0
        input_words = set(input_norm.split())
        name_words = set(self.normalize_string(name).split()) if name else set()
        shipping_words = set(self.normalize_string(shipping_name).split()) if shipping_name else set()
        all_record_words = name_words.union(shipping_words)
        
        overlap = len(input_words.intersection(all_record_words))
        total_input_words = len(input_words)
        
        if total_input_words > 0:
            overlap_ratio = overlap / total_input_words
            if overlap_ratio >= 0.5:
                validation_result["checks_passed"].append(f"Good word overlap: {overlap}/{total_input_words} words")
                validation_score += 1.0
            elif overlap_ratio >= 0.3:
                validation_result["checks_passed"].append(f"Moderate word overlap: {overlap}/{total_input_words} words")
                validation_score += 0.7
            else:
                validation_result["checks_failed"].append(f"Low word overlap: {overlap}/{total_input_words} words")
                validation_result["warnings"].append("Low word overlap - verify manually")
        
        # Validation Check 5: Score Threshold Validation
        max_validation_score += 1.0
        if score >= 0.9:
            validation_result["checks_passed"].append(f"High matching score: {score:.3f}")
            validation_score += 1.0
        elif score >= 0.75:
            validation_result["checks_passed"].append(f"Good matching score: {score:.3f}")
            validation_score += 0.8
        else:
            validation_result["checks_failed"].append(f"Low matching score: {score:.3f}")
            validation_result["is_valid"] = False
        
        # Validation Check 6: Company Name Consistency
        max_validation_score += 1.0
        if name and shipping_name:
            name_consistency = self.jaro_winkler_similarity(
                self.normalize_string(name), 
                self.normalize_string(shipping_name)
            )
            if name_consistency >= 0.3:  # Names should have some relationship
                validation_result["checks_passed"].append("Company name consistency verified")
                validation_score += 1.0
            else:
                validation_result["warnings"].append("Company name fields seem inconsistent")
                validation_score += 0.5
        
        # Calculate final validation score and confidence
        if max_validation_score > 0:
            validation_result["validation_score"] = validation_score / max_validation_score
        
        # Determine confidence level
        if validation_result["validation_score"] >= 0.9:
            validation_result["confidence"] = "very_high"
        elif validation_result["validation_score"] >= 0.8:
            validation_result["confidence"] = "high"
        elif validation_result["validation_score"] >= 0.6:
            validation_result["confidence"] = "medium"
        else:
            validation_result["confidence"] = "low"
            validation_result["is_valid"] = False
        
        return validation_result
    
    def generate_validation_report(self, results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Generate a comprehensive validation report for multiple matching results.
        
        Args:
            results: List of matching results with validation data
            
        Returns:
            Validation report with statistics and recommendations
        """
        report = {
            "total_tests": len(results),
            "valid_matches": 0,
            "invalid_matches": 0,
            "confidence_distribution": {
                "very_high": 0,
                "high": 0,
                "medium": 0,
                "low": 0
            },
            "validation_scores": [],
            "failed_checks": [],
            "warnings": [],
            "recommendations": []
        }
        
        for result in results:
            if result.get("result") == "match" and "validation" in result:
                validation = result["validation"]
                
                if validation["is_valid"]:
                    report["valid_matches"] += 1
                else:
                    report["invalid_matches"] += 1
                
                # Track confidence distribution
                confidence = validation["confidence"]
                if confidence in report["confidence_distribution"]:
                    report["confidence_distribution"][confidence] += 1
                
                # Collect validation scores
                report["validation_scores"].append(validation["validation_score"])
                
                # Collect failed checks
                report["failed_checks"].extend(validation["checks_failed"])
                
                # Collect warnings
                report["warnings"].extend(validation["warnings"])
        
        # Calculate statistics
        if report["validation_scores"]:
            report["average_validation_score"] = sum(report["validation_scores"]) / len(report["validation_scores"])
            report["min_validation_score"] = min(report["validation_scores"])
            report["max_validation_score"] = max(report["validation_scores"])
        
        # Generate recommendations
        if report["invalid_matches"] > 0:
            report["recommendations"].append(f"Review {report['invalid_matches']} invalid matches manually")
        
        if report["confidence_distribution"]["low"] > 0:
            report["recommendations"].append(f"Investigate {report['confidence_distribution']['low']} low-confidence matches")
        
        if report["confidence_distribution"]["medium"] > 0:
            report["recommendations"].append(f"Consider manual review for {report['confidence_distribution']['medium']} medium-confidence matches")
        
        return report
    
    def find_best_match(self, input_text: str, master_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Find the best matching record for the input carrier string.
        """
        if not input_text or not master_data:
            return {
                "result": "no_match",
                "input": input_text,
                "best_score": None,
                "chosen_scac": None,
                "master_record": None,
                "alternatives": [],
                "reasoning": "No input or master data provided"
            }
        
        # Score all records
        scored_records = []
        for record in master_data:
            score, reasoning = self.score_match(input_text, record)
            scored_records.append({
                "record": record,
                "score": score,
                "reasoning": reasoning
            })
        
        # Sort by score (descending)
        scored_records.sort(key=lambda x: x["score"], reverse=True)
        
        if not scored_records or scored_records[0]["score"] < 0.75:
            # No match
            return {
                "result": "no_match",
                "input": input_text,
                "best_score": scored_records[0]["score"] if scored_records else 0.0,
                "chosen_scac": None,
                "master_record": None,
                "alternatives": [],
                "reasoning": "No records meet minimum threshold (0.75)"
            }
        
        top_score = scored_records[0]["score"]
        second_score = scored_records[1]["score"] if len(scored_records) > 1 else 0.0
        score_lead = top_score - second_score
        
        # Check thresholds
        if top_score >= 0.82 and score_lead >= 0.07:
            # Clear match
            # Run validation on the match
            validation = self.validate_scac_match(input_text, scored_records[0]["record"], top_score)
            
            return {
                "result": "match",
                "input": input_text,
                "best_score": top_score,
                "chosen_scac": scored_records[0]["record"].get("SCAC"),
                "master_record": scored_records[0]["record"],
                "alternatives": [],
                "reasoning": f"Clear match: {scored_records[0]['reasoning']}",
                "validation": validation
            }
        elif top_score >= 0.75 and (score_lead >= 0.07 or len(scored_records) == 1):
            # Match when score is good and either has clear lead OR is the only candidate
            # Run validation on the match
            validation = self.validate_scac_match(input_text, scored_records[0]["record"], top_score)
            
            return {
                "result": "match",
                "input": input_text,
                "best_score": top_score,
                "chosen_scac": scored_records[0]["record"].get("SCAC"),
                "master_record": scored_records[0]["record"],
                "alternatives": [],
                "reasoning": f"Match: {scored_records[0]['reasoning']}",
                "validation": validation
            }
        elif top_score >= 0.75 and score_lead == 0.0 and len(scored_records) >= 2:
            # Special case: tie between multiple records - prefer the first one if it's the main record
            # Check if the first record is more "main" (shorter name, no regional indicators)
            first_record = scored_records[0]["record"]
            first_name = first_record.get("Name", "")
            first_shipping_name = first_record.get("Shipping Lines Name", "")
            
            # Simple heuristic: prefer records without regional indicators
            regional_indicators = ["usa", "americas", "china", "singapore", "thailand", "europe", "asia"]
            first_is_regional = any(indicator in first_shipping_name.lower() for indicator in regional_indicators)
            
            if not first_is_regional:
                # Prefer the main record
                # Run validation on the match
                validation = self.validate_scac_match(input_text, first_record, top_score)
                
                return {
                    "result": "match",
                    "input": input_text,
                    "best_score": top_score,
                    "chosen_scac": first_record.get("SCAC"),
                    "master_record": first_record,
                    "alternatives": [],
                    "reasoning": f"Match (preferred main record): {scored_records[0]['reasoning']}",
                    "validation": validation
                }
        elif top_score >= 0.75:
            # Ambiguous
            alternatives = []
            for i, scored in enumerate(scored_records[:3]):
                if scored["score"] > 0:
                    alternatives.append({
                        "score": scored["score"],
                        "SCAC": scored["record"].get("SCAC", ""),
                        "Name": scored["record"].get("Name", ""),
                        "Shipping Lines Name": scored["record"].get("Shipping Lines Name", "")
                    })
            
            return {
                "result": "ambiguous",
                "input": input_text,
                "best_score": top_score,
                "chosen_scac": None,
                "master_record": None,
                "alternatives": alternatives,
                "reasoning": f"Ambiguous: top score {top_score:.3f}, lead {score_lead:.3f} (need ≥0.07)"
            }
        else:
            # No match
            return {
                "result": "no_match",
                "input": input_text,
                "best_score": top_score,
                "chosen_scac": None,
                "master_record": None,
                "alternatives": [],
                "reasoning": "Score below minimum threshold (0.75)"
            }


def load_master_data(filename: str = "SCAC.json") -> List[Dict[str, Any]]:
    """
    Load master data from JSON file.
    
    Args:
        filename: Path to the JSON file containing master data
    
    Returns:
        List of master records
    """
    try:
        # Try to find the file in the current directory or script directory
        script_dir = os.path.dirname(os.path.abspath(__file__))
        file_path = os.path.join(script_dir, filename)
        
        if not os.path.exists(file_path):
            # Try current working directory
            file_path = filename
            
        with open(file_path, 'r', encoding='utf-8') as f:
            master_data = json.load(f)
        
        print(f"✅ Loaded {len(master_data)} records from {filename}")
        return master_data
        
    except FileNotFoundError:
        print(f"❌ File {filename} not found")
        return []
    except json.JSONDecodeError as e:
        print(f"❌ Invalid JSON in {filename}: {e}")
        return []
    except Exception as e:
        print(f"❌ Error loading {filename}: {e}")
        return []


def match_carrier(input_text: str, master_data: List[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    Main function to match a carrier name to master data.
    
    Args:
        input_text: The raw input carrier string
        master_data: JSON array of candidate records (optional, will load SCAC.json if not provided)
    
    Returns:
        JSON object following the strict schema
    """
    if master_data is None:
        master_data = load_master_data()
    
    if not master_data:
        return {
            "result": "no_match",
            "input": input_text,
            "best_score": None,
            "chosen_scac": None,
            "master_record": None,
            "alternatives": [],
            "reasoning": "No master data available"
        }
    
    matcher = CarrierMatcher()
    result = matcher.find_best_match(input_text, master_data)
    return result


# Example usage
if __name__ == "__main__":
    # Load real SCAC data
    master_data = load_master_data()
    
    if not master_data:
        print("❌ Could not load master data. Please ensure SCAC.json is in the same directory.")
        exit(1)
    
    # Test cases with real carriers from the dataset
    test_inputs = [
        "MSC",
        "MSCU", 
        "Mediterranean Shipping",
        "Maersk",
        "MAEU",
        "Hapag",
        "HLCU",
        "COSCO",
        "COSU",
        "ONE",
        "APL",
        "APLU",
        "CMA CGM",
        "CMAU",
        "Evergreen",
        "EGLV",
        "Yang Ming",
        "Unknown Carrier",
        "AML",  # Alaska Marine Lines
        "Arkas"  # Arkas Container Transport
    ]
    
    print("Carrier Matching Agent - Real SCAC Data Test Results")
    print("=" * 60)
    print(f"Testing with {len(master_data)} master records")
    print("=" * 60)
    
    for test_input in test_inputs:
        result = match_carrier(test_input, master_data)
        
        if result["result"] == "match":
            print(f"✅ '{test_input}' → {result['chosen_scac']} ({result['best_score']:.3f})")
            print(f"   {result['master_record']['Shipping Lines Name']}")
        elif result["result"] == "ambiguous":
            print(f"⚠️  '{test_input}' → AMBIGUOUS (top: {result['best_score']:.3f})")
            for alt in result['alternatives'][:2]:
                print(f"   {alt['SCAC']} - {alt['Name']} ({alt['score']:.3f})")
        else:
            print(f"❌ '{test_input}' → NO MATCH ({result['best_score']:.3f})")
        
        print()
