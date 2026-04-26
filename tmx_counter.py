import xml.etree.ElementTree as ET
import json
import os
from colorama import init, Fore, Style

# Initialize colorama for colored terminal output
init(autoreset=True)

def analyze_tmx(file_path, output_path):
    """
    Parses a TMX file, counts segments/words/chars, and runs a QA check for missing translations.
    """
    print(Fore.CYAN + f"Parsing {file_path}...\n")
    
    # Load and parse the XML (TMX) file
    try:
        tree = ET.parse(file_path)
        root = tree.getroot()
    except Exception as e:
        print(Fore.RED + f"Error reading file: {e}")
        return

    # Dictionary to hold our statistics
    stats = {}
    
    # Counter for QA warnings
    missing_count = 0

    # Find all translation units (<tu>) in the document
    for tu in root.findall('.//tu'):
        
        # Temporary dictionary to store language-text pairs for the current translation unit
        unit_data = {}
        
        # Find all language variants (<tuv>) within each unit
        for tuv in tu.findall('.//tuv'):
            
            # Extract the language code
            lang = tuv.get('{http://www.w3.org/XML/1998/namespace}lang')
            if not lang:
                for key, value in tuv.attrib.items():
                    if 'lang' in key:
                        lang = value
                        break
            
            if not lang:
                continue

            # Find the segment text (<seg>) safely
            seg = tuv.find('seg')
            text = ""
            if seg is not None and seg.text is not None:
                text = seg.text.strip()
                
            unit_data[lang] = text
            
        # --- QA CHECK LOGIC (NEW!) ---
        # Separate the languages that have text vs those that are empty
        has_text_langs = [l for l, t in unit_data.items() if t]
        empty_langs = [l for l, t in unit_data.items() if not t]
        
        # If one language has text but another is empty, we found a missing translation!
        if has_text_langs and empty_langs:
            source_text = unit_data[has_text_langs[0]] # Get the text that actually exists
            missing_langs_str = ", ".join(empty_langs)
            
            # Print a red warning directly to the terminal
            print(Fore.RED + f"🚨 QA Warning: Missing [{missing_langs_str}] translation for -> '{source_text}'")
            missing_count += 1
            
        # --- COUNTING LOGIC ---
        for lang, text in unit_data.items():
            if text: # Only count if there is actual text
                if lang not in stats:
                    stats[lang] = {'segments': 0, 'word_count': 0, 'character_count': 0}
                
                stats[lang]['segments'] += 1
                stats[lang]['character_count'] += len(text.replace(" ", ""))
                stats[lang]['word_count'] += len(text.split())

    # Display the results in the console
    print(Fore.GREEN + "\n--- TMX Analysis Results ---")
    
    # Display the total number of QA issues found
    if missing_count > 0:
        print(Fore.RED + f"Found {missing_count} missing translation(s) during parsing!\n")
        
    for lang, data in stats.items():
        print(Fore.YELLOW + f"Language: {lang}")
        print(f"  - Segments: {data['segments']}")
        print(f"  - Words: {data['word_count']}")
        print(f"  - Characters (no spaces): {data['character_count']}\n")

    # Save the results to an automated JSON output file
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, 'w', encoding='utf-8') as outfile:
        json.dump(stats, outfile, indent=4, ensure_ascii=False)
    
    print(Style.BRIGHT + Fore.CYAN + f"Results successfully saved to: {output_path}")

if __name__ == "__main__":
    # Define our relative file paths
    input_tmx = "input/Copy of Game of Thrones_s1e1.xlsx.tmx"
    output_json = "output/tmx_analysis_report.json"
    
    # Run the function
    analyze_tmx(input_tmx, output_json)