from app.llm.client import generate_structured
from app.llm.schemas import OrderExtraction

ORDER_EXTRACTION_SYSTEM = """Extract only the products, quantities, units, and language from the customer message. Do not match products to a catalogue. Do not calculate prices, tax, stock, or substitutions. If the message is unclear, set needs_clarification and ask one concise question in the customer's language. Return only the requested JSON structure."""

class OrderAgent:
    name = "Order Agent"

    def extract(self, customer_message: str) -> OrderExtraction:
        result = generate_structured(ORDER_EXTRACTION_SYSTEM, customer_message, OrderExtraction)
        return OrderExtraction.model_validate(result)
