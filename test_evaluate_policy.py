import asyncio
import json
import sys
from pathlib import Path

# Add project root to sys.path
sys.path.append(str(Path(__file__).resolve().parent))

from app.graphs.triage.nodes.extract_and_classify import extract_and_classify
from app.graphs.triage.nodes.evaluate_policy import evaluate_policy
from app.graphs.triage.state import TriageState


async def main():
    print("=" * 60)
    print("TESTING TRIAGE NODES: extract_and_classify -> evaluate_policy")
    print("=" * 60)

    # Realistic test scenario matching Section 4.2 of Refund Policy
    test_state: TriageState = {
        "workspace_id": "66f200000000000000000001",
        "raw_email": (
            "Hi Support team,\n\n"
            "My name is Sarah Connor (sarah.connor@cyberdyne.com). We have been using the Annual Pro plan for 45 days. "
            "Yesterday, our data pipeline completely halted due to a critical blocking defect in your sync service. "
            "Because this bug is blocking our core operations, we want to cancel our subscription and request a prorated refund immediately.\n\n"
            "Thanks,\nSarah Connor"
        ),
        "customer_name": None,
        "customer_email": None,
    }

    print("\n--- [STEP 1] Running extract_and_classify node ---")
    extract_output = await extract_and_classify(test_state)
    print(json.dumps(extract_output, indent=2))

    # Update state with step 1 output
    test_state.update(extract_output)

    print("\n--- [STEP 2] Running evaluate_policy node ---")
    eval_output = await evaluate_policy(test_state)
    print(json.dumps(eval_output, indent=2))

    print("\n" + "=" * 60)
    print("TEST COMPLETED SUCCESSFULLY!")
    print(f"Policy Determination: {eval_output.get('policy_determination')}")
    print(f"Evidence Citations: {len(eval_output.get('policy_evidence', []))} citations found")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
