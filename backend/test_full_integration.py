"""
End-to-end integration test for the complete RAG chatbot API.

Tests:
1. FastAPI endpoints (session, chat, history, health)
2. Neon Postgres integration (sessions, messages, timestamps)
3. Full Book RAG pipeline (retrieval, citations)
4. Selected Text Only Mode (isolation, no retrieval)
5. Clean API responses with citations
"""

import requests
import json
import time
from datetime import datetime

BASE_URL = "http://localhost:8000"

def print_section(title):
    """Print a formatted section header."""
    print("\n" + "=" * 80)
    print(f"  {title}")
    print("=" * 80)

def print_result(status, message):
    """Print a test result."""
    emoji = "[PASS]" if status else "[FAIL]"
    print(f"{emoji} {message}")

def test_full_integration():
    """Run complete end-to-end integration test."""
    print_section("RAG CHATBOT - FULL INTEGRATION TEST")
    print(f"Testing against: {BASE_URL}")
    print(f"Timestamp: {datetime.now().isoformat()}")

    test_results = {
        "passed": 0,
        "failed": 0,
        "errors": []
    }

    # TEST 1: Root Endpoint
    print_section("TEST 1: Root Endpoint")
    try:
        response = requests.get(f"{BASE_URL}/")
        if response.status_code == 200:
            data = response.json()
            print_result(True, f"Root endpoint returned 200 OK")
            print(f"  API Version: {data.get('version')}")
            print(f"  Message: {data.get('message')}")
            test_results["passed"] += 1
        else:
            print_result(False, f"Expected 200, got {response.status_code}")
            test_results["failed"] += 1
    except Exception as e:
        print_result(False, f"Error: {e}")
        test_results["failed"] += 1
        test_results["errors"].append(str(e))

    # TEST 2: Health Check
    print_section("TEST 2: Health Check - Verify Dependencies")
    try:
        response = requests.get(f"{BASE_URL}/api/v1/health")
        if response.status_code == 200:
            data = response.json()
            print_result(True, f"Health endpoint returned 200 OK")
            print(f"  Status: {data.get('status')}")
            print(f"  Qdrant: {data['dependencies'].get('qdrant')}")
            print(f"  Postgres: {data['dependencies'].get('postgres')}")

            if data.get('status') == 'healthy':
                print_result(True, "All dependencies are healthy")
                test_results["passed"] += 1
            else:
                print_result(False, f"System is {data.get('status')}")
                test_results["failed"] += 1
        else:
            print_result(False, f"Expected 200, got {response.status_code}")
            test_results["failed"] += 1
    except Exception as e:
        print_result(False, f"Error: {e}")
        test_results["failed"] += 1
        test_results["errors"].append(str(e))

    # TEST 3: Create Session (Neon Postgres Integration)
    print_section("TEST 3: Create Session - Neon Postgres Integration")
    session_id = None
    try:
        response = requests.post(f"{BASE_URL}/api/v1/session")
        if response.status_code == 201:
            data = response.json()
            session_id = data.get('session_id')
            created_at = data.get('created_at')

            print_result(True, f"Session created with status 201")
            print(f"  Session ID: {session_id}")
            print(f"  Created At: {created_at}")

            # Verify UUID format
            if len(session_id.split('-')) == 5:
                print_result(True, "Session ID is valid UUID format")
                test_results["passed"] += 1
            else:
                print_result(False, "Session ID is not valid UUID")
                test_results["failed"] += 1
        else:
            print_result(False, f"Expected 201, got {response.status_code}")
            test_results["failed"] += 1
    except Exception as e:
        print_result(False, f"Error: {e}")
        test_results["failed"] += 1
        test_results["errors"].append(str(e))

    if not session_id:
        print("\n[ERROR] Cannot continue tests without session ID")
        return

    # TEST 4: Full Book Mode - RAG Pipeline with Citations
    print_section("TEST 4: Full Book Mode - RAG Pipeline with Citations")
    try:
        chat_request = {
            "session_id": session_id,
            "question": "What is ROS2?",
            "mode": "full_book",
            "selected_text": None
        }

        print(f"Sending question: {chat_request['question']}")
        print(f"Mode: {chat_request['mode']}")

        start_time = time.time()
        response = requests.post(f"{BASE_URL}/api/v1/chat", json=chat_request)
        latency = time.time() - start_time

        if response.status_code == 200:
            data = response.json()

            print_result(True, f"Chat response received (latency: {latency:.2f}s)")
            print(f"\n  [ANSWER]")
            print(f"  {data['content'][:200]}...")

            # Verify response structure
            required_fields = ['message_id', 'role', 'content', 'created_at']
            missing_fields = [f for f in required_fields if f not in data]

            if not missing_fields:
                print_result(True, "All required fields present")
            else:
                print_result(False, f"Missing fields: {missing_fields}")
                test_results["failed"] += 1
                return

            # Verify role
            if data['role'] == 'assistant':
                print_result(True, "Role is 'assistant'")
            else:
                print_result(False, f"Role is '{data['role']}', expected 'assistant'")
                test_results["failed"] += 1

            # Verify citations
            citations = data.get('citations')
            if citations and len(citations) > 0:
                print_result(True, f"Citations present: {len(citations)} sources")
                print(f"\n  [CITATIONS]")
                for i, citation in enumerate(citations[:3], 1):
                    print(f"    {i}. {citation['section']}")
                    print(f"       File: {citation['file']}")
                    print(f"       URL: {citation['url']}")

                # Verify citation structure
                required_citation_fields = ['file', 'section', 'url']
                citation_valid = all(
                    all(f in c for f in required_citation_fields)
                    for c in citations
                )

                if citation_valid:
                    print_result(True, "All citations have required fields")
                    test_results["passed"] += 1
                else:
                    print_result(False, "Some citations missing required fields")
                    test_results["failed"] += 1
            else:
                print_result(False, "No citations returned (expected for full_book mode)")
                test_results["failed"] += 1
        else:
            print_result(False, f"Expected 200, got {response.status_code}")
            print(f"  Error: {response.text}")
            test_results["failed"] += 1
    except Exception as e:
        print_result(False, f"Error: {e}")
        test_results["failed"] += 1
        test_results["errors"].append(str(e))

    # TEST 5: Selected Text Only Mode - No Retrieval
    print_section("TEST 5: Selected Text Only Mode - Isolation Verification")
    try:
        selected_text = """
        ROS 2 (Robot Operating System 2) is a middleware framework.
        It uses DDS (Data Distribution Service) for communication.
        ROS 2 is designed for production robotics applications.
        """

        chat_request = {
            "session_id": session_id,
            "question": "What communication protocol does ROS 2 use?",
            "mode": "selected_text",
            "selected_text": selected_text
        }

        print(f"Sending question: {chat_request['question']}")
        print(f"Mode: {chat_request['mode']}")
        print(f"Selected text length: {len(selected_text)} characters")

        start_time = time.time()
        response = requests.post(f"{BASE_URL}/api/v1/chat", json=chat_request)
        latency = time.time() - start_time

        if response.status_code == 200:
            data = response.json()

            print_result(True, f"Chat response received (latency: {latency:.2f}s)")
            print(f"\n  [ANSWER]")
            print(f"  {data['content']}")

            # Verify NO citations in selected_text mode
            citations = data.get('citations')
            if citations is None:
                print_result(True, "No citations returned (correct for selected_text mode)")
                test_results["passed"] += 1
            else:
                print_result(False, f"Citations returned in selected_text mode: {citations}")
                test_results["failed"] += 1
        else:
            print_result(False, f"Expected 200, got {response.status_code}")
            print(f"  Error: {response.text}")
            test_results["failed"] += 1
    except Exception as e:
        print_result(False, f"Error: {e}")
        test_results["failed"] += 1
        test_results["errors"].append(str(e))

    # TEST 6: Validation - Missing selected_text
    print_section("TEST 6: Validation - Missing selected_text in selected_text mode")
    try:
        chat_request = {
            "session_id": session_id,
            "question": "What is ROS2?",
            "mode": "selected_text",
            "selected_text": None  # Missing required field
        }

        response = requests.post(f"{BASE_URL}/api/v1/chat", json=chat_request)

        if response.status_code == 400:
            data = response.json()
            print_result(True, f"Validation working - returned 400 Bad Request")
            print(f"  Error message: {data.get('detail')}")
            test_results["passed"] += 1
        else:
            print_result(False, f"Expected 400, got {response.status_code}")
            test_results["failed"] += 1
    except Exception as e:
        print_result(False, f"Error: {e}")
        test_results["failed"] += 1
        test_results["errors"].append(str(e))

    # TEST 7: Chat History - Neon Postgres Storage
    print_section("TEST 7: Chat History - Neon Postgres Storage & Timestamps")
    try:
        response = requests.get(f"{BASE_URL}/api/v1/chat/history/{session_id}")

        if response.status_code == 200:
            data = response.json()
            messages = data.get('messages', [])
            total_count = data.get('total_count', 0)

            print_result(True, f"History retrieved successfully")
            print(f"  Total messages: {total_count}")
            print(f"  Messages in response: {len(messages)}")

            # Verify we have messages from previous tests
            if total_count >= 4:  # At least 2 user + 2 assistant
                print_result(True, f"Messages stored correctly in Postgres")
            else:
                print_result(False, f"Expected at least 4 messages, found {total_count}")
                test_results["failed"] += 1
                return

            # Verify message structure and timestamps
            print(f"\n  [MESSAGE HISTORY]")
            for i, msg in enumerate(messages[:6], 1):
                print(f"    {i}. [{msg['role']}] {msg['content'][:50]}...")
                print(f"       Mode: {msg['mode']} | Time: {msg['created_at']}")

                # Verify timestamp format
                try:
                    datetime.fromisoformat(msg['created_at'])
                    timestamp_valid = True
                except:
                    timestamp_valid = False

                if not timestamp_valid:
                    print_result(False, f"Invalid timestamp format: {msg['created_at']}")
                    test_results["failed"] += 1
                    return

            print_result(True, "All timestamps are valid ISO 8601 format")

            # Verify chronological order
            timestamps = [datetime.fromisoformat(m['created_at']) for m in messages]
            is_ordered = all(timestamps[i] <= timestamps[i+1] for i in range(len(timestamps)-1))

            if is_ordered:
                print_result(True, "Messages are in chronological order")
                test_results["passed"] += 1
            else:
                print_result(False, "Messages are not in chronological order")
                test_results["failed"] += 1
        else:
            print_result(False, f"Expected 200, got {response.status_code}")
            test_results["failed"] += 1
    except Exception as e:
        print_result(False, f"Error: {e}")
        test_results["failed"] += 1
        test_results["errors"].append(str(e))

    # TEST 8: Invalid Session ID
    print_section("TEST 8: Error Handling - Invalid Session ID")
    try:
        fake_session_id = "00000000-0000-0000-0000-000000000000"
        response = requests.get(f"{BASE_URL}/api/v1/chat/history/{fake_session_id}")

        if response.status_code == 404:
            data = response.json()
            print_result(True, f"Correctly returned 404 for invalid session")
            print(f"  Error message: {data.get('detail')}")
            test_results["passed"] += 1
        else:
            print_result(False, f"Expected 404, got {response.status_code}")
            test_results["failed"] += 1
    except Exception as e:
        print_result(False, f"Error: {e}")
        test_results["failed"] += 1
        test_results["errors"].append(str(e))

    # FINAL SUMMARY
    print_section("TEST SUMMARY")
    total_tests = test_results["passed"] + test_results["failed"]
    pass_rate = (test_results["passed"] / total_tests * 100) if total_tests > 0 else 0

    print(f"\nTotal Tests: {total_tests}")
    print(f"Passed: {test_results['passed']} [PASS]")
    print(f"Failed: {test_results['failed']} [FAIL]")
    print(f"Pass Rate: {pass_rate:.1f}%")

    if test_results["errors"]:
        print(f"\nErrors encountered:")
        for i, error in enumerate(test_results["errors"], 1):
            print(f"  {i}. {error}")

    print("\n" + "=" * 80)

    if test_results["failed"] == 0:
        print("[SUCCESS] ALL INTEGRATION TESTS PASSED")
        print("FastAPI Backend is PRODUCTION READY")
    else:
        print("[WARNING] Some tests failed - review errors above")

    print("=" * 80 + "\n")

    return test_results

if __name__ == "__main__":
    try:
        results = test_full_integration()
    except requests.exceptions.ConnectionError:
        print("\n[ERROR] Could not connect to API server.")
        print("Make sure the server is running:")
        print("  cd backend && python -m uvicorn src.main:app --host 0.0.0.0 --port 8000")
    except Exception as e:
        print(f"\n[ERROR] Unexpected error: {e}")
        import traceback
        traceback.print_exc()
