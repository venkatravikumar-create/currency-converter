import os
import gradio as gr
import requests
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()
api_key = os.getenv("API_KEY") or os.getenv("GEMINI_API_KEY")
if not api_key:
    raise ValueError("Missing API_KEY or GEMINI_API_KEY in environment variables.")

client = genai.Client(api_key=api_key)
MODEL_NAME = "gemini-3.5-flash-lite"


def convert_currency(amount: float, from_currency: str, to_currency: str) -> dict:
    base = from_currency.strip().upper()
    target = to_currency.strip().upper()
    url = f"https://open.er-api.com/v6/latest/{base}"

    try:
        response = requests.get(url, timeout=15)
        response.raise_for_status()
        data = response.json()
    except requests.RequestException as e:
        return {"error": f"Network error while fetching rates: {str(e)}"}

    if data.get("result") != "success":
        return {"error": f"Unsupported or invalid base currency: {base}"}

    rates = data.get("rates", {})
    if target not in rates:
        return {"error": f"Unsupported or invalid target currency: {target}"}

    rate = float(rates[target])
    return {
        "amount": float(amount),
        "from_currency": base,
        "to_currency": target,
        "rate": rate,
        "converted_amount": round(float(amount) * rate, 4),
    }


currency_declaration = types.FunctionDeclaration(
    name="convert_currency",
    description="Convert currency using live exchange rates",
    parameters={
        "type": "object",
        "properties": {
            "amount": {"type": "number", "description": "Amount to convert"},
            "from_currency": {
                "type": "string",
                "description": "3-letter source currency code (e.g., USD)",
            },
            "to_currency": {
                "type": "string",
                "description": "3-letter target currency code (e.g., INR)",
            },
        },
        "required": ["amount", "from_currency", "to_currency"],
    },
)

config = types.GenerateContentConfig(
    tools=[types.Tool(function_declarations=[currency_declaration])],
    system_instruction=(
        "You are a currency converter assistant. "
        "Use convert_currency for conversions and show both the exchange rate and converted amount. "
        "If the tool returns an error, explain it clearly to the user."
    ),
)


def convert_with_ai(query: str) -> str:
    if not query.strip():
        return "Please type a conversion request, like: Convert 1 USD to INR"

    messages: list[types.Content | str] = [query.strip()]

    try:
        first_reply = client.models.generate_content(
            model=MODEL_NAME,
            contents=messages,
            config=config,
        )
    except Exception as e:
        return f"API Error: {str(e)}"

    parts = (
        first_reply.candidates[0].content.parts
        if first_reply.candidates
        and first_reply.candidates[0].content
        and first_reply.candidates[0].content.parts
        else []
    )
    call_part = next(
        (p for p in parts if hasattr(p, "function_call") and p.function_call), None
    )
    tool_call = call_part.function_call if call_part else None

    if not tool_call:
        return first_reply.text or ""

    args = tool_call.args or {}
    conversion_data = convert_currency(
        amount=args.get("amount", 1),
        from_currency=args.get("from_currency", "USD"),
        to_currency=args.get("to_currency", "INR"),
    )

    messages.append(first_reply.candidates[0].content)
    tool_reply = types.Part.from_function_response(
        name=tool_call.name,
        response={"result": conversion_data},
    )
    messages.append(types.Content(role="user", parts=[tool_reply]))

    final_reply = client.models.generate_content(
        model=MODEL_NAME,
        contents=messages,
        config=config,
    )
    return final_reply.text or ""



app = gr.Interface(
    fn=convert_with_ai,
    inputs=gr.Textbox(label="Your Request", placeholder="Convert 1 USD to INR"),
    outputs=gr.Textbox(label="Result"),
    title="Currency Converter",
    examples=[["Convert 1 USD to INR"], ["Convert 100 EUR to USD"]],
)

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 7860))
    app.launch(server_name="0.0.0.0", server_port=port)
