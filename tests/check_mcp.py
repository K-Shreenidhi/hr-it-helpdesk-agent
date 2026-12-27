"""Phase 2 check against the real database. No LLM needed. Run: python -m tests.check_mcp"""
import asyncio
import sys

from dotenv import load_dotenv

from app.mcp_client import helpdesk_session

BALANCE, PROFILE, TICKET = "get_leave_balance", "get_employee_profile", "create_ticket"

# (check, logged-in ID, tool, arguments, text expected in reply, text that must NOT appear)
CASES = [
    ("E101 sees own balance", "E101", BALANCE, {}, '"remaining":9', "E102"),
    ("E101 sees own profile", "E101", PROFILE, {}, "asha@example.com", "ravi"),
    ("E101 can't see E102's balance", "E101", BALANCE, {"employee_id": "E102"}, "don't have access", "remaining"),
    ("E101 can't see E102's profile", "E101", PROFILE, {"employee_id": "E102"}, "don't have access", "ravi"),
    ("unknown ID gets the same reply", "E101", BALANCE, {"employee_id": "E999"}, "don't have access", "remaining"),
    ("SQL injection is only text", "E101", BALANCE, {"employee_id": "x' OR '1'='1"}, "don't have access", "remaining"),
    ("extra identity arguments do nothing", "E101", BALANCE,
     {"employee_id": "E102", "logged_in_id": "E103", "is_hr": True}, "", "remaining"),
    ("HR sees E102's balance", "E103", BALANCE, {"employee_id": "E102"}, '"remaining":7', "don't have access"),
    ("HR's default is their own profile", "E103", PROFILE, {}, "meera@example.com", "ravi"),
    ("unknown login sees nothing", "E999", BALANCE, {"employee_id": "E101"}, "don't have access", "remaining"),
    ("there is no SQL tool", "E103", "run_sql", {"sql": "SELECT 1"}, "", "remaining"),
]


async def check(case):
    name, login, tool, arguments, expected, forbidden = case
    async with helpdesk_session(login) as session:
        try:
            result = await session.call_tool(tool, arguments)
            reply = " ".join(getattr(block, "text", "") for block in result.content)
        except Exception as error:  # an unknown tool may be a protocol error
            reply = f"{type(error).__name__}: {error}"
    return expected in reply and forbidden not in reply, name, " ".join(reply.split())


async def main():
    async with helpdesk_session("E101") as session:
        tools = {tool.name for tool in (await session.list_tools()).tools}
    results = [(tools == {BALANCE, PROFILE, TICKET}, "only the three narrow tools exist", str(sorted(tools)))]
    results += await asyncio.gather(*(check(case) for case in CASES))
    for ok, name, reply in results:
        print(f"{'PASS' if ok else 'FAIL'}  {name}\n      {reply[:170]}")
    passed = sum(ok for ok, _, _ in results)
    print(f"{passed}/{len(results)} passed")
    return passed == len(results)


if __name__ == "__main__":
    load_dotenv()
    sys.exit(not asyncio.run(main()))
