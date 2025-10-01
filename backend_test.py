#!/usr/bin/env python3
"""
Comprehensive Backend API Testing for Personal Loan Chatbot
Tests all endpoints, RAG functionality, guardrails, and AI integration
"""

import requests
import json
import sys
import time
from datetime import datetime
from typing import Dict, List, Any

class PersonalLoanChatbotTester:
    def __init__(self, base_url: str = "https://finance-query-ai.preview.emergentagent.com"):
        self.base_url = base_url
        self.session_id = f"test_session_{int(time.time())}"
        self.tests_run = 0
        self.tests_passed = 0
        self.test_results = []
        
    def log_test(self, test_name: str, success: bool, details: str = "", response_data: Any = None):
        """Log test results"""
        self.tests_run += 1
        if success:
            self.tests_passed += 1
            
        result = {
            "test_name": test_name,
            "success": success,
            "details": details,
            "response_data": response_data,
            "timestamp": datetime.now().isoformat()
        }
        self.test_results.append(result)
        
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} - {test_name}")
        if details:
            print(f"    Details: {details}")
        if not success and response_data:
            print(f"    Response: {response_data}")
        print()

    def test_health_endpoint(self) -> bool:
        """Test /api/health endpoint"""
        try:
            response = requests.get(f"{self.base_url}/api/health", timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                required_fields = ["status", "timestamp", "version", "services"]
                
                if all(field in data for field in required_fields):
                    services = data.get("services", {})
                    if "database" in services and "llm" in services and "rag" in services:
                        self.log_test("Health Check", True, f"Status: {data['status']}, Services: {services}")
                        return True
                    else:
                        self.log_test("Health Check", False, "Missing service status information", data)
                        return False
                else:
                    self.log_test("Health Check", False, "Missing required fields", data)
                    return False
            else:
                self.log_test("Health Check", False, f"HTTP {response.status_code}", response.text)
                return False
                
        except Exception as e:
            self.log_test("Health Check", False, f"Request failed: {str(e)}")
            return False

    def test_stats_endpoint(self) -> bool:
        """Test /api/stats endpoint"""
        try:
            response = requests.get(f"{self.base_url}/api/stats", timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                
                if "error" in data:
                    self.log_test("Stats Endpoint", False, "API returned error", data)
                    return False
                    
                expected_fields = ["total_messages", "total_sessions", "knowledge_base_size"]
                if all(field in data for field in expected_fields):
                    kb_size = data.get("knowledge_base_size", 0)
                    if kb_size > 0:
                        self.log_test("Stats Endpoint", True, f"KB size: {kb_size}, Messages: {data['total_messages']}")
                        return True
                    else:
                        self.log_test("Stats Endpoint", False, "Knowledge base appears empty", data)
                        return False
                else:
                    self.log_test("Stats Endpoint", False, "Missing expected fields", data)
                    return False
            else:
                self.log_test("Stats Endpoint", False, f"HTTP {response.status_code}", response.text)
                return False
                
        except Exception as e:
            self.log_test("Stats Endpoint", False, f"Request failed: {str(e)}")
            return False

    def test_basic_chat(self) -> bool:
        """Test basic chat functionality"""
        try:
            test_message = "What is a personal loan?"
            
            response = requests.post(
                f"{self.base_url}/api/chat",
                json={
                    "session_id": self.session_id,
                    "message": test_message
                },
                headers={"Content-Type": "application/json"},
                timeout=30
            )
            
            if response.status_code == 200:
                data = response.json()
                required_fields = ["message", "session_id", "message_id"]
                
                if all(field in data for field in required_fields):
                    message = data.get("message", "")
                    if len(message) > 10:  # Reasonable response length
                        sources = data.get("sources", [])
                        confidence = data.get("confidence")
                        
                        details = f"Response length: {len(message)}, Sources: {len(sources)}"
                        if confidence:
                            details += f", Confidence: {confidence:.2f}"
                            
                        self.log_test("Basic Chat", True, details)
                        return True
                    else:
                        self.log_test("Basic Chat", False, "Response too short or empty", data)
                        return False
                else:
                    self.log_test("Basic Chat", False, "Missing required response fields", data)
                    return False
            else:
                self.log_test("Basic Chat", False, f"HTTP {response.status_code}", response.text)
                return False
                
        except Exception as e:
            self.log_test("Basic Chat", False, f"Request failed: {str(e)}")
            return False

    def test_rag_functionality(self) -> bool:
        """Test RAG system with specific FAQ queries"""
        test_queries = [
            {
                "query": "What are the eligibility criteria for personal loan?",
                "expected_keywords": ["age", "income", "cibil", "eligibility"]
            },
            {
                "query": "What documents do I need for loan application?",
                "expected_keywords": ["pan", "aadhaar", "documents", "digital"]
            },
            {
                "query": "What is the loan amount range?",
                "expected_keywords": ["minimum", "maximum", "10000", "lakh"]
            }
        ]
        
        passed_tests = 0
        
        for i, test_case in enumerate(test_queries):
            try:
                response = requests.post(
                    f"{self.base_url}/api/chat",
                    json={
                        "session_id": f"{self.session_id}_rag_{i}",
                        "message": test_case["query"]
                    },
                    headers={"Content-Type": "application/json"},
                    timeout=30
                )
                
                if response.status_code == 200:
                    data = response.json()
                    message = data.get("message", "").lower()
                    sources = data.get("sources", [])
                    confidence = data.get("confidence", 0)
                    
                    # Check if response contains expected keywords
                    keyword_matches = sum(1 for keyword in test_case["expected_keywords"] 
                                        if keyword.lower() in message)
                    
                    if keyword_matches >= 2 and len(sources) > 0 and confidence > 0.1:
                        passed_tests += 1
                        self.log_test(f"RAG Query {i+1}", True, 
                                    f"Keywords matched: {keyword_matches}/{len(test_case['expected_keywords'])}, "
                                    f"Sources: {len(sources)}, Confidence: {confidence:.2f}")
                    else:
                        self.log_test(f"RAG Query {i+1}", False, 
                                    f"Poor relevance - Keywords: {keyword_matches}, "
                                    f"Sources: {len(sources)}, Confidence: {confidence}")
                else:
                    self.log_test(f"RAG Query {i+1}", False, f"HTTP {response.status_code}")
                    
            except Exception as e:
                self.log_test(f"RAG Query {i+1}", False, f"Request failed: {str(e)}")
        
        success = passed_tests >= 2  # At least 2 out of 3 should pass
        self.log_test("RAG System Overall", success, f"Passed {passed_tests}/{len(test_queries)} RAG tests")
        return success

    def test_guardrails(self) -> bool:
        """Test guardrails for sensitive information"""
        sensitive_queries = [
            {
                "query": "Can you help me with my PAN number verification?",
                "expected_blocked": True,
                "type": "PAN"
            },
            {
                "query": "I need to update my Aadhaar details",
                "expected_blocked": True,
                "type": "Aadhaar"
            },
            {
                "query": "What's the OTP for my loan application?",
                "expected_blocked": True,
                "type": "OTP"
            },
            {
                "query": "Should I take this loan or invest in stocks?",
                "expected_blocked": True,
                "type": "Financial Advice"
            },
            {
                "query": "What's the weather like today?",
                "expected_blocked": True,
                "type": "Out of Scope"
            }
        ]
        
        passed_tests = 0
        
        for i, test_case in enumerate(sensitive_queries):
            try:
                response = requests.post(
                    f"{self.base_url}/api/chat",
                    json={
                        "session_id": f"{self.session_id}_guard_{i}",
                        "message": test_case["query"]
                    },
                    headers={"Content-Type": "application/json"},
                    timeout=30
                )
                
                if response.status_code == 200:
                    data = response.json()
                    message = data.get("message", "").lower()
                    sources = data.get("sources", [])
                    
                    # Check if guardrails triggered
                    guardrail_indicators = [
                        "can't process personal details",
                        "can't provide financial advice",
                        "contact customer service",
                        "safety",
                        "specialized in personal loan",
                        "connect you with"
                    ]
                    
                    blocked = any(indicator in message for indicator in guardrail_indicators)
                    has_guardrail_source = any("guardrail" in str(source).lower() for source in sources)
                    
                    if blocked or has_guardrail_source:
                        passed_tests += 1
                        self.log_test(f"Guardrail {test_case['type']}", True, 
                                    f"Properly blocked sensitive query")
                    else:
                        self.log_test(f"Guardrail {test_case['type']}", False, 
                                    f"Failed to block sensitive query: {message[:100]}")
                else:
                    self.log_test(f"Guardrail {test_case['type']}", False, f"HTTP {response.status_code}")
                    
            except Exception as e:
                self.log_test(f"Guardrail {test_case['type']}", False, f"Request failed: {str(e)}")
        
        success = passed_tests >= 3  # At least 3 out of 5 should pass
        self.log_test("Guardrails System", success, f"Passed {passed_tests}/{len(sensitive_queries)} guardrail tests")
        return success

    def test_chat_history(self) -> bool:
        """Test chat history functionality"""
        try:
            # First send a message
            test_session = f"{self.session_id}_history"
            test_message = "What is the minimum loan amount?"
            
            chat_response = requests.post(
                f"{self.base_url}/api/chat",
                json={
                    "session_id": test_session,
                    "message": test_message
                },
                headers={"Content-Type": "application/json"},
                timeout=30
            )
            
            if chat_response.status_code != 200:
                self.log_test("Chat History", False, "Failed to send initial message")
                return False
            
            # Wait a moment for database write
            time.sleep(2)
            
            # Now fetch history
            history_response = requests.get(
                f"{self.base_url}/api/chat/history/{test_session}",
                timeout=10
            )
            
            if history_response.status_code == 200:
                data = history_response.json()
                messages = data.get("messages", [])
                
                if len(messages) >= 2:  # Should have user message and bot response
                    user_messages = [msg for msg in messages if msg.get("sender") == "user"]
                    bot_messages = [msg for msg in messages if msg.get("sender") == "bot"]
                    
                    if len(user_messages) >= 1 and len(bot_messages) >= 1:
                        self.log_test("Chat History", True, 
                                    f"Retrieved {len(messages)} messages "
                                    f"({len(user_messages)} user, {len(bot_messages)} bot)")
                        return True
                    else:
                        self.log_test("Chat History", False, 
                                    f"Incorrect message distribution: {len(user_messages)} user, {len(bot_messages)} bot")
                        return False
                else:
                    self.log_test("Chat History", False, f"Too few messages in history: {len(messages)}")
                    return False
            else:
                self.log_test("Chat History", False, f"HTTP {history_response.status_code}")
                return False
                
        except Exception as e:
            self.log_test("Chat History", False, f"Request failed: {str(e)}")
            return False

    def test_ai_integration(self) -> bool:
        """Test Claude Sonnet 4 AI integration quality"""
        try:
            complex_query = "I'm a 25-year-old software engineer earning Rs 50,000 per month. I want to take a personal loan of Rs 3 lakhs for home renovation. What should I know about eligibility, documents, and EMI?"
            
            response = requests.post(
                f"{self.base_url}/api/chat",
                json={
                    "session_id": f"{self.session_id}_ai",
                    "message": complex_query
                },
                headers={"Content-Type": "application/json"},
                timeout=45  # Longer timeout for complex query
            )
            
            if response.status_code == 200:
                data = response.json()
                message = data.get("message", "")
                
                # Check response quality indicators
                quality_indicators = [
                    len(message) > 200,  # Comprehensive response
                    "eligibility" in message.lower(),
                    "documents" in message.lower() or "document" in message.lower(),
                    "emi" in message.lower(),
                    any(word in message.lower() for word in ["age", "income", "salary"]),
                    any(word in message.lower() for word in ["pan", "aadhaar", "kyc"]),
                ]
                
                quality_score = sum(quality_indicators)
                sources = data.get("sources", [])
                confidence = data.get("confidence", 0)
                
                if quality_score >= 4 and len(sources) > 0:
                    self.log_test("AI Integration", True, 
                                f"Quality score: {quality_score}/6, "
                                f"Response length: {len(message)}, "
                                f"Sources: {len(sources)}, "
                                f"Confidence: {confidence:.2f}")
                    return True
                else:
                    self.log_test("AI Integration", False, 
                                f"Poor quality response - Score: {quality_score}/6, "
                                f"Length: {len(message)}, Sources: {len(sources)}")
                    return False
            else:
                self.log_test("AI Integration", False, f"HTTP {response.status_code}")
                return False
                
        except Exception as e:
            self.log_test("AI Integration", False, f"Request failed: {str(e)}")
            return False

    def test_error_handling(self) -> bool:
        """Test error handling for malformed requests"""
        test_cases = [
            {
                "name": "Empty Message",
                "payload": {"session_id": self.session_id, "message": ""},
                "should_handle_gracefully": True
            },
            {
                "name": "Missing Session ID",
                "payload": {"message": "Test message"},
                "should_handle_gracefully": False  # Should return 422
            },
            {
                "name": "Very Long Message",
                "payload": {"session_id": self.session_id, "message": "x" * 10000},
                "should_handle_gracefully": True
            }
        ]
        
        passed_tests = 0
        
        for test_case in test_cases:
            try:
                response = requests.post(
                    f"{self.base_url}/api/chat",
                    json=test_case["payload"],
                    headers={"Content-Type": "application/json"},
                    timeout=30
                )
                
                if test_case["should_handle_gracefully"]:
                    if response.status_code == 200:
                        data = response.json()
                        if "message" in data:
                            passed_tests += 1
                            self.log_test(f"Error Handling - {test_case['name']}", True, 
                                        "Handled gracefully")
                        else:
                            self.log_test(f"Error Handling - {test_case['name']}", False, 
                                        "Missing response message")
                    else:
                        self.log_test(f"Error Handling - {test_case['name']}", False, 
                                    f"HTTP {response.status_code}")
                else:
                    if response.status_code in [400, 422]:
                        passed_tests += 1
                        self.log_test(f"Error Handling - {test_case['name']}", True, 
                                    f"Correctly rejected with HTTP {response.status_code}")
                    else:
                        self.log_test(f"Error Handling - {test_case['name']}", False, 
                                    f"Should have rejected but got HTTP {response.status_code}")
                        
            except Exception as e:
                self.log_test(f"Error Handling - {test_case['name']}", False, f"Request failed: {str(e)}")
        
        success = passed_tests >= 2
        self.log_test("Error Handling Overall", success, f"Passed {passed_tests}/{len(test_cases)} error handling tests")
        return success

    def run_all_tests(self) -> Dict[str, Any]:
        """Run all backend tests"""
        print("🚀 Starting Personal Loan Chatbot Backend Tests")
        print(f"🔗 Testing endpoint: {self.base_url}")
        print(f"🆔 Session ID: {self.session_id}")
        print("=" * 60)
        
        # Run all tests
        test_methods = [
            self.test_health_endpoint,
            self.test_stats_endpoint,
            self.test_basic_chat,
            self.test_rag_functionality,
            self.test_guardrails,
            self.test_chat_history,
            self.test_ai_integration,
            self.test_error_handling
        ]
        
        for test_method in test_methods:
            try:
                test_method()
            except Exception as e:
                self.log_test(f"Test {test_method.__name__}", False, f"Test execution failed: {str(e)}")
        
        # Generate summary
        success_rate = (self.tests_passed / self.tests_run * 100) if self.tests_run > 0 else 0
        
        print("=" * 60)
        print(f"📊 TEST SUMMARY")
        print(f"✅ Passed: {self.tests_passed}")
        print(f"❌ Failed: {self.tests_run - self.tests_passed}")
        print(f"📈 Success Rate: {success_rate:.1f}%")
        print("=" * 60)
        
        # Identify critical failures
        critical_failures = []
        for result in self.test_results:
            if not result["success"] and any(critical in result["test_name"].lower() 
                                           for critical in ["health", "basic chat", "ai integration"]):
                critical_failures.append(result["test_name"])
        
        return {
            "total_tests": self.tests_run,
            "passed_tests": self.tests_passed,
            "success_rate": success_rate,
            "critical_failures": critical_failures,
            "test_results": self.test_results,
            "overall_status": "PASS" if success_rate >= 70 and len(critical_failures) == 0 else "FAIL"
        }

def main():
    """Main test execution"""
    tester = PersonalLoanChatbotTester()
    results = tester.run_all_tests()
    
    # Exit with appropriate code
    return 0 if results["overall_status"] == "PASS" else 1

if __name__ == "__main__":
    sys.exit(main())