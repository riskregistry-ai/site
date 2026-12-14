"""Exercise the published, read-only HTTP API and MCP with a real client."""

import argparse
import asyncio
import ssl

import httpx2
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client


async def check(site, api, cafile, release):
    ctx = ssl.create_default_context(cafile=cafile)
    async with httpx2.AsyncClient(verify=ctx, timeout=30, trust_env=False) as client:

        async def read(url, expected=200):
            response = await client.get(url)
            if response.status_code != expected:
                raise AssertionError((url, response.status_code, response.text[:200]))
            return response

        response = await read(api + "/v1/releases")
        assert response.json()["release"] == release
        record = (await read(site + "/R-1110.001.json")).json()
        assert record["release"] == release
        data = (await read(api + "/v1/records/riskregistry:R-1110.001")).json()
        assert data["name"] == record["name"]
        assert data["concern"] == record["concern"]
        assert (await read(data["citation"])).status_code == 200
        for host in (site, api):
            for path in (
                "/media/editorial-social.jpg",
                "/data/risks/",
                "/api/registry/snapshot/",
                "/data/tenants/",
            ):
                await read(host + path, 404)
        await read(api + "/v1/records/R-1110.001?release=999912.9", 404)
        await read(api + "/v1/relationships/R-1110.001?depth=4", 422)
        assert len((await read(api + "/openapi.json")).json()["paths"]) == 8
        assert (
            await read(api + "/v1/search?q=prompt&edition=owasp_llm_2025&class_id=1")
        ).json()["total"] > 0
        print("HTTPS, pinned citation, public boundaries and versioned API verified")
        async with (
            streamable_http_client(site + "/mcp", http_client=client) as streams,
            ClientSession(streams[0], streams[1]) as session,
        ):
            initialized = await session.initialize()
            print(initialized.server_info)
            tools = await session.list_tools()
            calls = {
                "get_record": {"id": "R-1110.001"},
                "browse": {"parent": "R-1100"},
                "search": {
                    "q": "prompt",
                    "edition": "owasp_llm_2025",
                    "class_id": "1",
                },
                "relationships": {"id": "R-1110.001", "depth": 2},
                "rules": {"section": 8},
                "editions": {},
                "get_node": {"edition": "owasp_llm_2025", "node": "LLM01"},
                "releases": {},
            }
            assert {tool.name for tool in tools.tools} == calls.keys()
            for name, params in calls.items():
                result = await session.call_tool(name, {**params, "release": release})
                assert not result.is_error, (name, str(result)[:200])
                assert release in str(result.content)
                if name == "get_record":
                    assert record["name"] in str(result.content)
                print("MCP", name, "OK")
            unknown = await session.call_tool("browse", {"release": "999912.9"})
            assert unknown.is_error


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", required=True)
    parser.add_argument("--api", required=True)
    parser.add_argument("--release", required=True)
    parser.add_argument("--cafile")
    asyncio.run(check(**vars(parser.parse_args())))
