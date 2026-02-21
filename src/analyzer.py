import sys
import json
import hashlib
import os
OPCODES = {
    0x00: "OP_0",
    0x51: "OP_1", 0x52: "OP_2", 0x53: "OP_3", 0x54: "OP_4", 0x55: "OP_5", 0x56: "OP_6", 0x57: "OP_7", 
    0x58: "OP_8", 0x59: "OP_9", 0x5a: "OP_10", 0x5b: "OP_11", 0x5c: "OP_12", 0x5d: "OP_13", 0x5e: "OP_14", 
    0x5f: "OP_15", 0x60: "OP_16",
    0x61: "OP_NOP",
    0x6a: "OP_RETURN",
    0x76: "OP_DUP",
    0x82: "OP_SIZE",
    0xa8: "OP_SHA256",
    0xa9: "OP_HASH160",
    0xaa: "OP_SHA1",
    0xab: "OP_RIPEMD160",
    0x87: "OP_EQUAL",
    0x88: "OP_EQUALVERIFY",
    0xac: "OP_CHECKSIG",
    0xad: "OP_CHECKSIGVERIFY",
    0xae: "OP_CHECKMULTISIG",
    0xaf: "OP_CHECKMULTISIGVERIFY",
    0xb0: "OP_NOP1", 0xb1: "OP_CHECKLOCKTIMEVERIFY", 0xb2: "OP_CHECKSEQUENCEVERIFY",
}

# Fill in common opcodes that are often missed
OPCODES.update({
    0xa6: "OP_RIPEMD160",
    0xa7: "OP_SHA1",
    0xa8: "OP_SHA256",
    0xa9: "OP_HASH160",
    0xaa: "OP_SHA1",
    0xab: "OP_RIPEMD160",
})

def double_sha256(data: bytes) -> bytes:
    return hashlib.sha256(hashlib.sha256(data).digest()).digest()

def hash160(data: bytes) -> bytes:
    h = hashlib.sha256(data).digest()
    r = hashlib.new('ripemd160')
    r.update(h)
    return r.digest()

class Buffer:
    def __init__(self, data: bytes):
        self.data = data
        self.pos = 0

    def read(self, n: int) -> bytes:
        res = self.data[self.pos:self.pos+n]
        self.pos += n
        return res

    def read_varint(self) -> int:
        b = self.read(1)[0]
        if b < 0xfd:
            return b
        elif b == 0xfd:
            return int.from_bytes(self.read(2), 'little')
        elif b == 0xfe:
            return int.from_bytes(self.read(4), 'little')
        else:
            return int.from_bytes(self.read(8), 'little')

    def read_varint_base128(self) -> int:
        n = 0
        while True:
            b = self.read(1)[0]
            n = (n << 7) | (b & 0x7f)
            if b & 0x80:
                n += 1
            else:
                return n

    def remaining(self):
        return self.data[self.pos:]

    def is_empty(self):
        return self.pos >= len(self.data)

def base58_encode(data: bytes) -> str:
    alphabet = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
    num = int.from_bytes(data, 'big')
    res = ""
    while num > 0:
        num, rem = divmod(num, 58)
        res = alphabet[rem] + res
    
    # Handle leading zeros
    for b in data:
        if b == 0:
            res = alphabet[0] + res
        else:
            break
    return res

def base58check_encode(version: int, payload: bytes) -> str:
    data = bytes([version]) + payload
    checksum = double_sha256(data)[:4]
    return base58_encode(data + checksum)

# Bech32 implementation
CHARSET = "qpzry9x8gf2tvdw0s3jn54khce6mua7l"

def bech32_polymod(values):
    generator = [0x3b6a57b2, 0x26508e6d, 0x1ea119fa, 0x3d4233dd, 0x2a1462b3]
    chk = 1
    for value in values:
        top = chk >> 25
        chk = (chk & 0x1ffffff) << 5 ^ value
        for i in range(5):
            chk ^= generator[i] if ((top >> i) & 1) else 0
    return chk

def bech32_hrp_expand(hrp):
    return [ord(x) >> 5 for x in hrp] + [0] + [ord(x) & 31 for x in hrp]

def bech32_create_checksum(hrp, data, spec):
    values = bech32_hrp_expand(hrp) + data
    const = 0x3fffffff if spec == 1 else 0x2bc830a3 # Bech32 vs Bech32m
    polymod = bech32_polymod(values + [0, 0, 0, 0, 0, 0]) ^ const
    return [(polymod >> 5 * (5 - i)) & 31 for i in range(6)]

def convertbits(data, frombits, tobits, pad=True):
    acc = 0
    bits = 0
    ret = []
    maxv = (1 << tobits) - 1
    max_acc = (1 << (frombits + tobits - 1)) - 1
    for value in data:
        if value < 0 or (value >> frombits):
            return None
        acc = ((acc << frombits) | value) & max_acc
        bits += frombits
        while bits >= tobits:
            bits -= tobits
            ret.append((acc >> bits) & maxv)
    if pad:
        if bits:
            ret.append((acc << (tobits - bits)) & maxv)
    elif bits >= frombits or ((acc << (tobits - bits)) & maxv):
        return None
    return ret

def bech32_encode(hrp, witness_version, witness_program):
    spec = 1 if witness_version == 0 else 2
    data = [witness_version] + convertbits(witness_program, 8, 5)
    checksum = bech32_create_checksum(hrp, data, spec)
    return hrp + '1' + ''.join([CHARSET[d] for d in data + checksum])

def disassemble_script(script_bytes: bytes) -> str:
    parts = []
    buf = Buffer(script_bytes)
    while not buf.is_empty():
        opcode = buf.read(1)[0]
        if opcode == 0:
            parts.append("OP_0")
        elif 1 <= opcode <= 75:
            data = buf.read(opcode)
            parts.append(f"OP_PUSHBYTES_{opcode} {data.hex()}")
        elif opcode == 76:
            length = int.from_bytes(buf.read(1), 'little')
            data = buf.read(length)
            parts.append(f"OP_PUSHDATA1 {data.hex()}")
        elif opcode == 77:
            length = int.from_bytes(buf.read(2), 'little')
            data = buf.read(length)
            parts.append(f"OP_PUSHDATA2 {data.hex()}")
        elif opcode == 78:
            length = int.from_bytes(buf.read(4), 'little')
            data = buf.read(length)
            parts.append(f"OP_PUSHDATA4 {data.hex()}")
        elif opcode in OPCODES:
            parts.append(OPCODES[opcode])
        else:
            parts.append(f"OP_UNKNOWN_{hex(opcode)}")
    return " ".join(parts)

def classify_output_script(script_hex: str):
    script = bytes.fromhex(script_hex)
    asm = disassemble_script(script)
    
    # P2PKH: OP_DUP OP_HASH160 OP_PUSHBYTES_20 <hash> OP_EQUALVERIFY OP_CHECKSIG
    if script.startswith(bytes.fromhex("76a914")) and script.endswith(bytes.fromhex("88ac")) and len(script) == 25:
        pkh = script[3:23]
        return "p2pkh", base58check_encode(0, pkh), asm
    
    # P2SH: OP_HASH160 OP_PUSHBYTES_20 <hash> OP_EQUAL
    if script.startswith(bytes.fromhex("a914")) and script.endswith(bytes.fromhex("87")) and len(script) == 23:
        sh = script[2:22]
        return "p2sh", base58check_encode(5, sh), asm
    
    # Segwit: OP_n <data>
    if len(script) >= 4:
        opcode = script[0]
        version = -1
        if opcode == 0x00: version = 0
        elif 0x51 <= opcode <= 0x60: version = opcode - 0x50
        
        if version != -1 and script[1] == len(script) - 2:
            program = script[2:]
            if version == 0:
                if len(program) == 20:
                    return "p2wpkh", bech32_encode("bc", 0, program), asm
                elif len(program) == 32:
                    return "p2wsh", bech32_encode("bc", 0, program), asm
            elif version == 1 and len(program) == 32:
                return "p2tr", bech32_encode("bc", 1, program), asm

    if script.startswith(bytes.fromhex("6a")):
        return "op_return", None, asm
        
    return "unknown", None, asm

def get_op_return_info(script_hex: str):
    script = bytes.fromhex(script_hex)
    buf = Buffer(script)
    if buf.read(1)[0] != 0x6a: return None
    
    data_bytes = b""
    while not buf.is_empty():
        opcode = buf.read(1)[0]
        if 1 <= opcode <= 75: data_bytes += buf.read(opcode)
        elif opcode == 76: data_bytes += buf.read(int.from_bytes(buf.read(1), 'little'))
        elif opcode == 77: data_bytes += buf.read(int.from_bytes(buf.read(2), 'little'))
        elif opcode == 78: data_bytes += buf.read(int.from_bytes(buf.read(4), 'little'))
    
    data_hex = data_bytes.hex()
    try:
        data_utf8 = data_bytes.decode('utf-8')
    except:
        data_utf8 = None
        
    protocol = "unknown"
    if data_hex.startswith("6f6d6e69"): protocol = "omni"
    elif data_hex.startswith("0109f91102"): protocol = "opentimestamps"
    
    return data_hex, data_utf8, protocol

class Transaction:
    def __init__(self, data: bytes, prevouts=None):
        self.data = data
        self.prevouts = prevouts or {} # (txid, vout) -> {value_sats, script_pubkey_hex}
        self.parse()

    def _serialize_wtxid(self):
        if not self.segwit: return None
        # WTXID includes marker, flag and witness
        # Since self.data is likely the full raw_tx, we just use it
        return double_sha256(self.data)[::-1]

    def _encode_varint(self, n):
        if n < 0xfd: return n.to_bytes(1, 'little')
        if n <= 0xffff: return b'\xfd' + n.to_bytes(2, 'little')
        if n <= 0xffffffff: return b'\xfe' + n.to_bytes(4, 'little')
        return b'\xff' + n.to_bytes(8, 'little')

    def parse(self):
        buf = Buffer(self.data)
        self.version = int.from_bytes(buf.read(4), 'little')
        
        # Check for Segwit marker (00 01)
        if len(buf.data) > buf.pos + 2 and buf.data[buf.pos] == 0x00 and buf.data[buf.pos+1] == 0x01:
            buf.read(2) # marker + flag
            self.segwit = True
        else:
            self.segwit = False
            
        # Inputs
        vin_count = buf.read_varint()
        self.vin = []
        for _ in range(vin_count):
            txid = buf.read(32)[::-1].hex()
            vout = int.from_bytes(buf.read(4), 'little')
            script_sig_len = buf.read_varint()
            script_sig_hex = buf.read(script_sig_len).hex()
            sequence = int.from_bytes(buf.read(4), 'little')
            self.vin.append({
                "txid": txid,
                "vout": vout,
                "script_sig_hex": script_sig_hex,
                "sequence": sequence,
                "witness": []
            })
            
        # Outputs
        vout_count = buf.read_varint()
        self.vout = []
        for i in range(vout_count):
            value = int.from_bytes(buf.read(8), 'little')
            spk_len = buf.read_varint()
            spk_hex = buf.read(spk_len).hex()
            self.vout.append({
                "n": i,
                "value_sats": value,
                "script_pubkey_hex": spk_hex
            })
            
        # Witness
        if self.segwit:
            for i in range(vin_count):
                item_count = buf.read_varint()
                witness_items = []
                for _ in range(item_count):
                    item_len = buf.read_varint()
                    witness_items.append(buf.read(item_len).hex())
                self.vin[i]["witness"] = witness_items
                
        self.locktime = int.from_bytes(buf.read(4), 'little')
        self.pos_in_buf = buf.pos
        self.data = self.data[:self.pos_in_buf]
        self.pos_in_buf = buf.pos

    def get_txid(self):
        # Always non-segwit serialized
        buf = Buffer(self.data)
        buf.read(4) # version
        if buf.data[buf.pos] == 0:
            # Reconstruct legacy-style
            legacy_data = self.data[:4]
            buf.read(2) # skip marker/flag
            # Copy inputs, outputs, locktime
            # This is tricky because of varints. 
            # Easier to just use fields.
            pass
        
        # Proper way: build the legacy serialization
        parts = [self.version.to_bytes(4, 'little')]
        parts.append(len(self.vin).to_bytes(1, 'little')) # TODO: handle long varint
        # Wait, I should just use a proper serializer for ID
        return self._serialize_id().hex()

    def _serialize_id(self):
        res = self.version.to_bytes(4, 'little')
        res += self._encode_varint(len(self.vin))
        for vin in self.vin:
            res += bytes.fromhex(vin["txid"])[::-1]
            res += vin["vout"].to_bytes(4, 'little')
            res += self._encode_varint(len(vin["script_sig_hex"]) // 2)
            res += bytes.fromhex(vin["script_sig_hex"])
            res += vin["sequence"].to_bytes(4, 'little')
        res += self._encode_varint(len(self.vout))
        for vout in self.vout:
            res += vout["value_sats"].to_bytes(8, 'little')
            res += self._encode_varint(len(vout["script_pubkey_hex"]) // 2)
            res += bytes.fromhex(vout["script_pubkey_hex"])
        res += self.locktime.to_bytes(4, 'little')
        return double_sha256(res)[::-1]

    def _serialize_wtxid(self):
        if not self.segwit: return None
        return double_sha256(self.data)[::-1]
    
    def analyze(self):
        txid = self._serialize_id().hex()
        wtxid = self._serialize_wtxid().hex() if self.segwit else None
        
        
        base_size = len(self._serialize_id_full())
        total_size = len(self.data)
        weight = base_size * 3 + total_size
        vbytes = (weight + 3) // 4
        
        total_input_sats = 0
        vin_reports = []
        for i, vin in enumerate(self.vin):
            # Match prevout
            key = f"{vin['txid']}:{vin['vout']}"
            po = self.prevouts.get(key)
            if not po:
                pass
            
            val = po["value_sats"] if po else 0
            spk = po["script_pubkey_hex"] if po else ""
            total_input_sats += val
            
            # Input Classification
            script_type, address, _ = classify_output_script(spk) if spk else ("unknown", None, "")
            
            # Refine input script_type (e.g. p2sh-p2wpkh)
            # This is simplified. Real logic checks scriptSig and witness.
            if script_type == "p2sh":
                sig = bytes.fromhex(vin["script_sig_hex"])
                if len(sig) > 0 and sig[0] == 0x16 and sig[1] == 0x00 and sig[2] == 0x14:
                    script_type = "p2sh-p2wpkh"
                elif len(sig) > 0 and sig[0] == 0x22 and sig[1] == 0x00 and sig[2] == 0x20:
                    script_type = "p2sh-p2wsh"
                else:
                    script_type = "unknown"
            elif script_type == "p2wpkh":
                pass # remains p2wpkh
            elif script_type == "p2wsh":
                pass
            elif script_type == "p2tr":
                if len(vin["witness"]) == 1:
                    script_type = "p2tr_keypath"
                else:
                    script_type = "p2tr_scriptpath"
            
            # Relative Timelock
            seq = vin["sequence"]
            rt = {"enabled": False}
            if not (seq & (1 << 31)):
                rt["enabled"] = True
                if seq & (1 << 22):
                    rt["type"] = "time"
                    rt["value"] = (seq & 0xffff) * 512
                else:
                    rt["type"] = "blocks"
                    rt["value"] = seq & 0xffff
            
            vin_reports.append({
                "txid": vin["txid"],
                "vout": vin["vout"],
                "sequence": vin["sequence"],
                "script_sig_hex": vin["script_sig_hex"],
                "script_asm": disassemble_script(bytes.fromhex(vin["script_sig_hex"])),
                "witness": vin["witness"],
                "script_type": script_type,
                "address": address,
                "prevout": {
                    "value_sats": val,
                    "script_pubkey_hex": spk
                },
                "relative_timelock": rt
            })
            
            # Witness script disassembly for p2wsh
            if (script_type == "p2wsh" or script_type == "p2sh-p2wsh") and vin["witness"]:
                vin_reports[-1]["witness_script_asm"] = disassemble_script(bytes.fromhex(vin["witness"][-1]))

        total_output_sats = sum(v["value_sats"] for v in self.vout)
        fee_sats = total_input_sats - total_output_sats
        fee_rate = fee_sats / vbytes if vbytes > 0 else 0
        
        vout_reports = []
        for v in self.vout:
            st, addr, asm = classify_output_script(v["script_pubkey_hex"])
            out = {
                "n": v["n"],
                "value_sats": v["value_sats"],
                "script_pubkey_hex": v["script_pubkey_hex"],
                "script_asm": asm,
                "script_type": st,
                "address": addr
            }
            if st == "op_return":
                data_hex, data_utf8, protocol = get_op_return_info(v["script_pubkey_hex"])
                out.update({
                    "op_return_data_hex": data_hex,
                    "op_return_data_utf8": data_utf8,
                    "op_return_protocol": protocol
                })
            vout_reports.append(out)
            
        # Locktime Analysis
        lt_type = "none"
        if self.locktime > 0:
            if self.locktime < 500000000:
                lt_type = "block_height"
            else:
                lt_type = "unix_timestamp"
                
        # RBF Signaling
        rbf = any(v["sequence"] < 0xfffffffe for v in self.vin)
        
        # Warnings
        warnings = []
        if fee_sats > 1000000 or fee_rate > 200: warnings.append({"code": "HIGH_FEE"})
        if any(v["value_sats"] < 546 and v["script_type"] != "op_return" for v in vout_reports):
            warnings.append({"code": "DUST_OUTPUT"})
        if any(v["script_type"] == "unknown" for v in vout_reports):
            warnings.append({"code": "UNKNOWN_OUTPUT_SCRIPT"})
        if rbf: warnings.append({"code": "RBF_SIGNALING"})
        
        # Segwit Savings
        savings = None
        if self.segwit:
            witness_bytes = total_size - base_size
            legacy_weight = total_size * 4
            savings = {
                "witness_bytes": witness_bytes,
                "non_witness_bytes": base_size,
                "total_bytes": total_size,
                "weight_actual": weight,
                "weight_if_legacy": legacy_weight,
                "savings_pct": round((1 - weight / legacy_weight) * 100, 2) if legacy_weight > 0 else 0
            }

        return {
            "ok": True,
            "network": "mainnet",
            "segwit": self.segwit,
            "txid": txid,
            "wtxid": wtxid,
            "version": self.version,
            "locktime": self.locktime,
            "size_bytes": total_size,
            "weight": weight,
            "vbytes": vbytes,
            "total_input_sats": total_input_sats,
            "total_output_sats": total_output_sats,
            "fee_sats": fee_sats,
            "fee_rate_sat_vb": round(fee_rate, 2),
            "rbf_signaling": rbf,
            "locktime_type": lt_type,
            "locktime_value": self.locktime,
            "segwit_savings": savings,
            "vin": vin_reports,
            "vout": vout_reports,
            "warnings": warnings
        }

    def _serialize_id_full(self):
        # Same as _serialize_id but returns the bytes
        res = self.version.to_bytes(4, 'little')
        res += self._encode_varint(len(self.vin))
        for vin in self.vin:
            res += bytes.fromhex(vin["txid"])[::-1]
            res += vin["vout"].to_bytes(4, 'little')
            res += self._encode_varint(len(vin["script_sig_hex"]) // 2)
            res += bytes.fromhex(vin["script_sig_hex"])
            res += vin["sequence"].to_bytes(4, 'little')
        res += self._encode_varint(len(self.vout))
        for vout in self.vout:
            res += vout["value_sats"].to_bytes(8, 'little')
            res += self._encode_varint(len(vout["script_pubkey_hex"]) // 2)
            res += bytes.fromhex(vout["script_pubkey_hex"])
        res += self.locktime.to_bytes(4, 'little')
        return res

def xor_data(data, key, offset=0):
    if not key or all(b == 0 for b in key): return data
    res = bytearray(data)
    kl = len(key)
    for i in range(len(res)):
        res[i] ^= key[(i + offset) % kl]
    return bytes(res)

def decompress_amount(n):
    if n == 0: return 0
    n -= 1
    e = n % 10
    n //= 10
    if e < 9:
        d = (n % 9) + 1
        n //= 9
        res = n * 10 + d
    else:
        res = n + 1
    while e > 0:
        res *= 10
        e -= 1
    return res

def decode_undo_tx(buf):
    undos = []
    # Note: The number of inputs in the tx must be known to read the right number of undos.
    # But common format stores them grouped.
    pass

def calculate_merkle_root(txids):
    if not txids: return "0"*64
    layer = [bytes.fromhex(txid)[::-1] for txid in txids]
    while len(layer) > 1:
        next_layer = []
        for i in range(0, len(layer), 2):
            left = layer[i]
            right = layer[i+1] if i+1 < len(layer) else left
            next_layer.append(double_sha256(left + right))
        layer = next_layer
    return layer[0][::-1].hex()

def parse_block_full(blk_path, rev_path, xor_path):
    with open(xor_path, "rb") as f:
        xor_key = f.read()

    # Read first block: [magic 4B][size 4B][block_data size B]
    with open(blk_path, "rb") as f:
        hdr = xor_data(f.read(8), xor_key, 0)
        blk_size = int.from_bytes(hdr[4:], "little")
        block_data = xor_data(f.read(blk_size), xor_key, 8)

    # Read rev file: [magic 4B][size 4B][rev_data size B]
    with open(rev_path, "rb") as f:
        rev_hdr = xor_data(f.read(8), xor_key, 0)
        rev_size = int.from_bytes(rev_hdr[4:], "little")
        rev_data = xor_data(f.read(rev_size), xor_key, 8)

    blk_buf = Buffer(block_data)
    rev_buf = Buffer(rev_data)

    # Parse block header (80 bytes)
    header_raw = blk_buf.read(80)
    h = Buffer(header_raw)
    version = int.from_bytes(h.read(4), "little")
    prev_hash = h.read(32)[::-1].hex()
    merkle_root_header = h.read(32)[::-1].hex()
    timestamp = int.from_bytes(h.read(4), "little")
    bits = h.read(4)[::-1].hex()
    nonce = int.from_bytes(h.read(4), "little")
    block_hash = double_sha256(header_raw)[::-1].hex()

    # Parse transactions
    tx_count = blk_buf.read_varint()
    parsed_txs = []
    for i in range(tx_count):
        tx_obj = Transaction(blk_buf.data[blk_buf.pos:])
        blk_buf.pos += tx_obj.pos_in_buf
        parsed_txs.append({"tx_obj": tx_obj, "is_coinbase": i == 0})

    # Parse undo data from rev file
    # Format: CompactSize(n_tx_undo) then for each non-coinbase tx:
    #   CompactSize(n_inputs) then for each input:
    #     Base128(compressed_amount) + Base128(nSize) + script_data + Base128(nCode)
    prevouts_map = {}
    _n_tx_undo = rev_buf.read_varint()  # CompactSize: number of undo records

    for i in range(1, tx_count):
        tx_obj = parsed_txs[i]["tx_obj"]
        n_inputs = rev_buf.read_varint()  # CompactSize: inputs in this tx undo

        for j in range(n_inputs):
            # Bitcoin Core CTxInUndo serialization (SER_DISK):
            # 1. nCode (height << 1 | coinbase_flag) (Base128)
            # 2. nVersion (Base128)
            # 3. Compressed amount (Base128)
            # 4. Compressed script nSize (Base128) + payload

            _n_code = rev_buf.read_varint_base128()
            _n_version = rev_buf.read_varint_base128()
            amount_comp = rev_buf.read_varint_base128()
            amount = decompress_amount(amount_comp)

            # Compressed script: nSize (Base128) + data
            n_size = rev_buf.read_varint_base128()
            if n_size == 0:        # P2PKH: 20-byte pubkey hash
                script_hex = "76a914" + rev_buf.read(20).hex() + "88ac"
            elif n_size == 1:      # P2SH: 20-byte script hash
                script_hex = "a914" + rev_buf.read(20).hex() + "87"
            elif 2 <= n_size <= 5: # P2PK: 32-byte x-coordinate
                pk_x = rev_buf.read(32)
                if n_size in (2, 3):   # compressed pubkey, prefix = n_size
                    script_hex = "21" + bytes([n_size]).hex() + pk_x.hex() + "ac"
                else:                  # uncompressed, parity in n_size
                    pfx = bytes([4 + (n_size & 1)])
                    script_hex = "41" + pfx.hex() + pk_x.hex() + ("00" * 32) + "ac"
            else:                  # Raw script: (n_size - 6) bytes
                script_hex = rev_buf.read(n_size - 6).hex()

            if j < len(tx_obj.vin):
                inp = tx_obj.vin[j]
                prevouts_map[f"{inp['txid']}:{inp['vout']}"] = {
                    "value_sats": amount,
                    "script_pubkey_hex": script_hex
                }

    # Consume optional trailing 32-byte block hash
    if rev_buf.pos + 32 <= len(rev_buf.data):
        rev_buf.read(32)

    # Analyze all transactions
    tx_reports = []
    total_fees = 0
    total_weight = 0
    script_summary = {}

    for i, ptx in enumerate(parsed_txs):
        tx_obj = ptx["tx_obj"]
        tx_obj.prevouts = prevouts_map
        rep = tx_obj.analyze()
        tx_reports.append(rep)
        total_weight += rep["weight"]
        if i > 0:
            total_fees += rep["fee_sats"]
        for v in rep["vout"]:
            st = v["script_type"]
            script_summary[st] = script_summary.get(st, 0) + 1

    # BIP34 height from coinbase scriptSig
    coinbase_tx = tx_reports[0]
    cb_sig = bytes.fromhex(coinbase_tx["vin"][0]["script_sig_hex"])
    bip34_height = 0
    if len(cb_sig) > 0:
        h_len = cb_sig[0]
        if 1 <= h_len <= 8 and len(cb_sig) > h_len:
            bip34_height = int.from_bytes(cb_sig[1:1+h_len], "little")

    txids = [r["txid"] for r in tx_reports]
    calc_merkle = calculate_merkle_root(txids)

    block_report = {
        "ok": True,
        "mode": "block",
        "block_header": {
            "version": version,
            "prev_block_hash": prev_hash,
            "merkle_root": merkle_root_header,
            "merkle_root_valid": calc_merkle == merkle_root_header,
            "timestamp": timestamp,
            "bits": bits,
            "nonce": nonce,
            "block_hash": block_hash
        },
        "tx_count": tx_count,
        "coinbase": {
            "bip34_height": bip34_height,
            "coinbase_script_hex": coinbase_tx["vin"][0]["script_sig_hex"],
            "total_output_sats": coinbase_tx["total_output_sats"]
        },
        "transactions": tx_reports,
        "block_stats": {
            "total_fees_sats": total_fees,
            "total_weight": total_weight,
            "avg_fee_rate_sat_vb": round(total_fees / (total_weight / 4), 2) if total_weight > 0 else 0,
            "script_type_summary": script_summary
        }
    }

    os.makedirs("out", exist_ok=True)
    with open(f"out/{block_hash}.json", "w") as f:
        json.dump(block_report, f, indent=2)

    return block_report

def main():
    if len(sys.argv) < 2:
        print(json.dumps({"ok": False, "error": {"code": "INVALID_ARGS", "message": "No fixture provided"}}))
        sys.exit(1)

    if sys.argv[1] == "--block":
        if len(sys.argv) < 5:
            print(json.dumps({"ok": False, "error": {"code": "INVALID_ARGS", "message": "Usage: --block blk rev xor"}}))
            sys.exit(1)
        try:
            parse_block_full(sys.argv[2], sys.argv[3], sys.argv[4])
        except Exception as e:
            print(json.dumps({"ok": False, "error": {"code": "ERROR", "message": str(e)}}))
            import traceback
            traceback.print_exc(file=sys.stderr)
            sys.exit(1)
    else:
        # Transaction mode
        try:
            with open(sys.argv[1], 'r') as f:
                fix = json.load(f)
            
            prevouts = {}
            for po in fix.get("prevouts", []):
                prevouts[f"{po['txid']}:{po['vout']}"] = po
                
            tx = Transaction(bytes.fromhex(fix["raw_tx"]), prevouts)
            report = tx.analyze()
            
            # Write to out/
            os.makedirs("out", exist_ok=True)
            with open(f"out/{report['txid']}.json", 'w') as f:
                json.dump(report, f, indent=2)
                
            if "mode" not in fix:
                print(json.dumps(report, indent=2))
                
        except Exception as e:
            print(json.dumps({"ok": False, "error": {"code": "ERROR", "message": str(e)}}))
            sys.exit(1)

if __name__ == "__main__":
    main()
