import unittest

import jarvis_tool_registry as registry


class ToolRegistryTests(unittest.TestCase):
    def test_tool_catalog(self):
        names = {item["name"] for item in registry.list_tools()}
        self.assertTrue({"calculator", "date_time", "text_stats", "json_format",
                         "url_validate", "unit_convert", "text_sha256", "wiki_search", "web_search", "csv_inspect", "document_extract", "reverse_engineering", "reverse_engagement", "onion_fetch", "free_network_status", "free_network_diagnostics"}.issubset(names))

    def test_calculator(self):
        result = registry.run_tool("calculator", {"expression": "(12 + 8) * 3"})
        self.assertEqual(result["result"]["result"], 60)

    def test_calculator_rejects_code(self):
        with self.assertRaises(ValueError):
            registry.run_tool("calculator", {"expression": "__import__('os').system('whoami')"})

    def test_calculator_rejects_nested_power_tower_without_hanging(self):
        import time
        expressions = [
            "((((((9**100)**100)**100)**100)**100)**100)**100",
            "9**9**9**9",
            "(1 << 1000)" * 1,
        ]
        for expression in expressions:
            start = time.monotonic()
            with self.assertRaises(ValueError):
                registry.run_tool("calculator", {"expression": expression})
            self.assertLess(time.monotonic() - start, 1.0)

    def test_calculator_bounds_intermediate_integer_growth(self):
        with self.assertRaises(ValueError):
            registry.run_tool("calculator", {"expression": "(2**100)**100"})
        self.assertEqual(registry.run_tool("calculator", {"expression": "2**10"})["result"]["result"], 1024)

    def test_unit_conversion(self):
        result = registry.run_tool("unit_convert", {"value": 1, "from": "km", "to": "m"})
        self.assertEqual(result["result"]["converted"], 1000)

    def test_unit_conversion_rejects_dimensions(self):
        with self.assertRaises(ValueError):
            registry.run_tool("unit_convert", {"value": 1, "from": "kg", "to": "m"})

    def test_json_formatter(self):
        result = registry.run_tool("json_format", {"json": '{"ok":true,"count":2}'})
        self.assertIn('"ok": true', result["result"]["formatted"])

    def test_onion_fetch_rejects_non_onion_destinations(self):
        with self.assertRaises(ValueError):
            registry.run_tool("onion_fetch", {"url": "https://example.com/"})

    def test_onion_fetch_requires_explicit_tor_proxy(self):
        import os
        from unittest.mock import patch
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(RuntimeError, "tor_gateway_not_configured"):
                registry.run_tool("onion_fetch", {"url": "http://example.onion/"})

    def test_url_parser_does_not_fetch(self):
        result = registry.run_tool("url_validate", {"url": "https://example.com/path"})
        self.assertEqual(result["result"]["host"], "example.com")

    def test_csv_inspection(self):
        result = registry.run_tool("csv_inspect", {"csv": "name,score\nAsha,90\nRavi,85"})
        self.assertEqual(result["result"]["row_count"], 2)
        self.assertEqual(result["result"]["columns"], ["name", "score"])

    def test_document_extract_text(self):
        import base64
        payload = base64.b64encode("JARVIS document test".encode()).decode()
        result = registry.run_tool("document_extract", {
            "filename": "sample.txt", "content_base64": payload
        })
        self.assertEqual(result["result"]["text"], "JARVIS document test")

    def test_document_extract_rejects_unsupported_format(self):
        import base64
        payload = base64.b64encode(b"data").decode()
        with self.assertRaises(ValueError):
            registry.run_tool("document_extract", {
                "filename": "sample.exe", "content_base64": payload
            })

    def test_document_extract_decodes_html_entities(self):
        import base64
        payload = base64.b64encode(b"<html><body>A &amp; B</body></html>").decode()
        result = registry.run_tool("document_extract", {
            "filename": "sample.html", "content_base64": payload
        })
        self.assertIn("A & B", result["result"]["text"])

    def test_document_extract_rejects_bad_base64(self):
        with self.assertRaises(ValueError):
            registry.run_tool("document_extract", {
                "filename": "sample.txt", "content_base64": "%%%invalid%%%"
            })

    def test_document_extract_docx(self):
        import base64
        import io
        import zipfile
        xml = b'<?xml version="1.0"?><w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>Hello DOCX</w:t></w:r></w:p></w:body></w:document>'
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("word/document.xml", xml)
        payload = base64.b64encode(buffer.getvalue()).decode()
        result = registry.run_tool("document_extract", {
            "filename": "sample.docx", "content_base64": payload
        })
        self.assertIn("Hello DOCX", result["result"]["text"])

    def test_document_extract_pdf_text_best_effort(self):
        import base64
        fake_pdf = b"%PDF-1.4\nstream\n(Hello PDF) Tj\nendstream\n%%EOF"
        payload = base64.b64encode(fake_pdf).decode()
        result = registry.run_tool("document_extract", {
            "filename": "sample.pdf", "content_base64": payload
        })
        self.assertIn("Hello PDF", result["result"]["text"])

    def test_web_search_rejects_empty_query_without_network(self):
        with self.assertRaises(ValueError):
            registry.run_tool("web_search", {"query": ""})

    def test_web_search_normalizes_result_whitespace(self):
        import io
        from unittest.mock import patch

        html = (
            b'<a class="result__a" href="https://example.com">Hello   search\n  result</a>'
            b'<div class="result__snippet">A   useful\n snippet</div>'
        )
        with patch("urllib.request.urlopen", return_value=io.BytesIO(html)):
            result = registry.run_tool("web_search", {"query": "jarvis", "limit": 1})
        item = result["result"]["results"][0]
        self.assertEqual(item["title"], "Hello search result")
        self.assertEqual(item["snippet"], "A useful snippet")

    def test_wiki_search_rejects_empty_query_without_network(self):
        with self.assertRaises(ValueError):
            registry.run_tool("wiki_search", {"query": ""})

    def test_reverse_engineering_static_analysis(self):
        import base64
        payload = base64.b64encode(b"MZ" + b"hello world" + b"powershell").decode()
        result = registry.run_tool("reverse_engineering", {"filename": "sample.exe", "content_base64": payload})
        self.assertEqual(result["result"]["file_type"], "PE/DOS executable (MZ header; PE signature not fully validated)")
        self.assertFalse(result["result"]["executed"])
        self.assertTrue(result["result"]["indicators"])

    def test_reverse_engineering_rejects_bad_base64(self):
        with self.assertRaises(ValueError):
            registry.run_tool("reverse_engineering", {"filename": "sample.bin", "content_base64": "%%%"})

    def test_reverse_engagement_returns_review_only_suggestion(self):
        result = registry.run_tool("reverse_engagement", {
            "post_text": "We learned that small experiments improve product onboarding.",
            "goal": "ask_question",
            "tone": "curious",
            "platform": "LinkedIn",
            "audience_context": "Product designers"
        })
        data = result["result"]
        self.assertEqual(data["mode"], "suggestion_only")
        self.assertFalse(data["sent"])
        self.assertTrue(data["requires_user_review"])
        self.assertEqual(data["platform"], "LinkedIn")
        self.assertEqual(len(data["draft_replies"]), 1)
        self.assertTrue(data["engagement_plan"])

    def test_reverse_engagement_rejects_invalid_goal_and_empty_post(self):
        with self.assertRaises(ValueError):
            registry.run_tool("reverse_engagement", {"post_text": "hello", "goal": "mass_follow"})
        with self.assertRaises(ValueError):
            registry.run_tool("reverse_engagement", {"post_text": " "})

    def test_unknown_tool(self):
        with self.assertRaises(KeyError):
            registry.run_tool("shell", {"command": "echo unsafe"})


    def test_satellite_imagery_validates_area_and_dates_without_network(self):
        with self.assertRaises(ValueError):
            registry.run_tool("satellite_imagery_search", {
                "bbox": [77.0, 28.0, 77.005, 28.005],
                "start_date": "2026-01-01", "end_date": "2026-01-31"
            })
        with self.assertRaises(ValueError):
            registry.run_tool("satellite_imagery_search", {
                "bbox": [77.0, 28.0, 78.0, 29.0],
                "start_date": "2026-02-01", "end_date": "2026-01-01"
            })

    def test_satellite_imagery_search_returns_scene_metadata(self):
        import io
        import json
        from unittest.mock import patch
        response = {
            "features": [{
                "id": "scene-123", "collection": "sentinel-2-l2a",
                "bbox": [77.0, 28.0, 78.0, 29.0],
                "properties": {"datetime": "2026-01-10T05:00:00Z", "eo:cloud_cover": 4.2},
                "assets": {"thumbnail": {"href": "https://example-bucket.s3.amazonaws.com/thumb.jpg"},
                           "unsafe": {"href": "http://not-https.example/file"}}
            }]
        }
        with patch("jarvis_satellite_imagery.urlopen", return_value=io.BytesIO(json.dumps(response).encode())):
            result = registry.run_tool("satellite_imagery_search", {
                "bbox": [77.0, 28.0, 78.0, 29.0],
                "start_date": "2026-01-01", "end_date": "2026-01-31",
                "max_cloud_cover": 20, "limit": 3
            })
        data = result["result"]
        self.assertEqual(data["scene_count"], 1)
        self.assertEqual(data["scenes"][0]["id"], "scene-123")
        self.assertIn("thumbnail", data["scenes"][0]["assets"])
        self.assertNotIn("unsafe", data["scenes"][0]["assets"])
        self.assertIn("not live imagery", " ".join(data["limitations"]))

    def test_planet_tasking_requires_configuration_and_cost_approval(self):
        import os
        from unittest.mock import patch
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(RuntimeError, "planet_tasking_not_configured"):
                registry.run_tool("satellite_tasking_quote", {
                    "geometry": {"type": "Point", "coordinates": [77.2, 28.6]}
                })
        with patch.dict(os.environ, {"PL_API_KEY": "test-key"}):
            with self.assertRaisesRegex(PermissionError, "explicit_user_cost_approval_required"):
                registry.run_tool("satellite_tasking_submit", {
                    "geometry": {"type": "Point", "coordinates": [77.2, 28.6]}
                })

    def test_planet_tasking_quote_and_submit_use_fixed_api(self):
        import os
        from unittest.mock import patch
        import jarvis_planet_tasking as tasking
        with patch.dict(os.environ, {"PL_API_KEY": "test-key"}):
            with patch.object(tasking, "_request", return_value={"estimated_quota_cost": 12}) as request:
                quote = registry.run_tool("satellite_tasking_quote", {
                    "geometry": {"type": "Point", "coordinates": [77.2, 28.6]}
                })
                self.assertFalse(quote["result"]["order_submitted"])
                self.assertEqual(request.call_args.args[0:2], ("POST", "/pricing/"))
            with patch.object(tasking, "_request", return_value={"id": "12345678-1234-4234-8234-123456789abc", "status": "RECEIVED"}) as request:
                submitted = registry.run_tool("satellite_tasking_submit", {
                    "geometry": {"type": "Point", "coordinates": [77.2, 28.6]},
                    "confirm_cost": True
                })
                self.assertEqual(submitted["result"]["order_id"], "12345678-1234-4234-8234-123456789abc")
                self.assertEqual(request.call_args.args[0:2], ("POST", "/orders/"))

    def test_planet_tasking_rejects_invalid_geometry_and_order_ids(self):
        import jarvis_planet_tasking as tasking
        with self.assertRaises(ValueError):
            tasking._geometry({"geometry": {"type": "Point", "coordinates": [181, 91]}})
        with self.assertRaises(ValueError):
            tasking.status({"order_id": "not-a-uuid"})

    def test_satellite_imagery_rejects_unknown_collection(self):
        with self.assertRaises(ValueError):
            registry.run_tool("satellite_imagery_search", {
                "bbox": [77.0, 28.0, 78.0, 29.0],
                "start_date": "2026-01-01", "end_date": "2026-01-31",
                "collection": "private-camera-feed"
            })


if __name__ == "__main__":
    unittest.main()


    def test_free_network_status_registered_and_safe(self):
        from unittest.mock import patch
        with patch("jarvis_network_manager.status", return_value={"mode": "offline_or_no_route", "internet_reachable": False}):
            result = registry.run_tool("free_network_status", {})
        self.assertEqual(result["result"]["mode"], "offline_or_no_route")

    def test_free_network_diagnostics_registered(self):
        from unittest.mock import patch
        with patch("jarvis_network_manager.diagnostics", return_value={"recommendation": "offline/local"}):
            result = registry.run_tool("free_network_diagnostics", {})
        self.assertIn("offline/local", result["result"]["recommendation"])
