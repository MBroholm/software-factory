"""Image-owned inert inputs for the explicitly designated native model probe."""

MODEL = {"model": "gpt-6.1-sol", "reasoning_effort": "low", "auth_mode": "chatgpt"}
APPROVED_PAYLOAD = {
    "specification": 'Synthetic isolated compatibility probe. Write only /workspace/native-proof.txt containing exactly "isolated model edit\\n" (one trailing newline). Read it back. Do not access the network, Git, credentials or other files. Do not create a commit or PR. Return outcome done using the provided result schema; no test-suite result is requested.'
}
README = b"Synthetic isolated model fixture.\n"
EDIT = b"isolated model edit\n"
