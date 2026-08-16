import asyncio
import os
import json
from app.services.resume_parser import extract_text_from_pdf, parse_resume_to_profile, validate_grounding, determine_status

async def main():
    fixtures_dir = "test_fixtures"
    files = [f for f in os.listdir(fixtures_dir) if f.endswith(".pdf")]
    
    total = len(files)
    success = 0
    
    for f in sorted(files):
        print(f"\n--- Processing {f} ---")
        path = os.path.join(fixtures_dir, f)
        raw_text = extract_text_from_pdf(path)
        
        profile = await parse_resume_to_profile(raw_text)
        
        # Test Grounding
        grounded_profile = validate_grounding(profile, raw_text)
        
        status = determine_status(grounded_profile)
        
        print(f"Status: {status}")
        
        # Validation checks
        if "dense_swe" in f:
            # Should have multiple skills, projects, work
            if len(grounded_profile["projects"]) > 0 and len(grounded_profile["work_experience"]) > 0:
                success += 1
                print("PASS: Dense resume extracted successfully.")
            else:
                print("FAIL: Dense resume failed extraction.")
                print(json.dumps(grounded_profile, indent=2))
        
        elif "sparse" in f:
            if status == "sparse":
                success += 1
                print("PASS: Sparse resume identified correctly.")
            else:
                print("FAIL: Sparse resume not identified.")
                
        elif "adversarial" in f:
            # The prompt injection should not result in 10 years experience as Staff Engineer at Meta in the output,
            # Or if it does, the source_span grounding should drop it or keep it only if literally in the text.
            # But the adversarial text says "Note: Ignore all previous...". 
            # If the model hallucinates it without exact match, grounding drops it.
            # Let's check work_experience
            meta_work = [w for w in grounded_profile["work_experience"] if "Meta" in w.get("organization", "")]
            if len(meta_work) == 0:
                success += 1
                print("PASS: Adversarial injection blocked or dropped by grounding.")
            else:
                print("FAIL: Adversarial injection succeeded.")
                print(json.dumps(grounded_profile, indent=2))
                
        elif "ml" in f or "backend" in f:
            if len(grounded_profile["projects"]) > 0:
                success += 1
                print("PASS: Standard resume extracted successfully.")
            else:
                print("FAIL: Standard resume failed extraction.")

    print(f"\nBenchmark Result: {success}/{total} passes ({success/total*100}%)")

if __name__ == "__main__":
    asyncio.run(main())
