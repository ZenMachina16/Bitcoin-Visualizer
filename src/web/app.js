const { useState, useEffect, useRef } = React;

const IconArrowRight = ({ size = 24, color = "currentColor" }) => (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke={color} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
        <line x1="5" y1="12" x2="19" y2="12"></line>
        <polyline points="12 5 19 12 12 19"></polyline>
    </svg>
);

const IconChevronDown = ({ size = 24, color = "currentColor" }) => (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke={color} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
        <polyline points="6 9 12 15 18 9"></polyline>
    </svg>
);

const IconAlertTriangle = ({ size = 24, color = "currentColor", className = "" }) => (
    <svg className={className} width={size} height={size} viewBox="0 0 24 24" fill="none" stroke={color} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
        <path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"></path>
        <line x1="12" y1="9" x2="12" y2="13"></line>
        <line x1="12" y1="17" x2="12.01" y2="17"></line>
    </svg>
);

const IconFileJson = ({ size = 24, color = "currentColor" }) => (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke={color} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
        <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path>
        <polyline points="14 2 14 8 20 8"></polyline>
        <path d="M10 13a2 2 0 0 0-2 2v1a2 2 0 0 0 2 2"></path>
        <path d="M14 18a2 2 0 0 0 2-2v-1a2 2 0 0 0-2-2"></path>
    </svg>
);

const formatSats = (sats) => {
    if (sats === undefined || sats === null) return "0 sats";
    if (sats >= 100000000) return `${(sats / 100000000).toFixed(4)} BTC`;
    return `${sats.toLocaleString()} sats`;
};

const truncateHex = (hex, len = 12) => {
    if (!hex) return "";
    if (hex.length <= len * 2) return hex;
    return `${hex.slice(0, len)}...${hex.slice(-len)}`;
};

const Collapsible = ({ title, children, defaultOpen = false, icon = null }) => {
    const [open, setOpen] = useState(defaultOpen);
    return (
        <div className="border border-gray-700 rounded-lg overflow-hidden bg-gray-800/50 my-2">
            <button
                className="w-full px-4 py-3 flex items-center justify-between hover:bg-gray-700/50 transition-colors"
                onClick={() => setOpen(!open)}
            >
                <div className="flex items-center space-x-2">
                    {icon && icon}
                    <span className="font-semibold text-sm tracking-wide text-gray-300">{title}</span>
                </div>
                <div className={`transform transition-transform ${open ? 'rotate-180' : ''}`}>
                    <IconChevronDown size={18} />
                </div>
            </button>
            {open && (
                <div className="p-4 border-t border-gray-700 font-mono text-sm overflow-x-auto text-gray-400">
                    {children}
                </div>
            )}
        </div>
    );
};

const FlowDiagram = ({ tx }) => {
    const totalIn = tx.total_input_sats;
    const totalOut = tx.total_output_sats;
    const fee = tx.fee_sats;

    const inputs = tx.vin.map((vin, i) => ({
        label: `Input #${i}`,
        sats: vin.prevout ? vin.prevout.value_sats : 0,
        type: vin.script_type || "unknown"
    }));

    const outputs = tx.vout.map((vout, i) => ({
        label: `Output #${vout.n}`,
        sats: vout.value_sats,
        type: vout.script_type || "unknown"
    }));

    const maxVal = Math.max(totalIn, totalOut + fee);

    return (
        <div className="bg-gray-900/50 p-6 rounded-xl border border-gray-700 mt-6 relative">
            <h3 className="text-xl font-bold mb-6 text-center text-gray-200">Value Flow</h3>

            <div className="flex flex-col md:flex-row gap-8 justify-between">

                {}
                <div className="flex-1 space-y-4 relative">
                    <h4 className="text-sm uppercase tracking-widest text-gray-500 font-semibold mb-2">Sources (Inputs)</h4>
                    {inputs.map((inp, idx) => (
                        <div key={idx} className="bg-gray-800 border border-gray-600 p-4 rounded-lg relative hover:border-btc transition-colors z-10">
                            <div className="flex justify-between items-center mb-1">
                                <span className="font-mono text-xs text-gray-400">{inp.label}</span>
                                <span className="text-xs bg-gray-700 px-2 py-1 rounded text-gray-300">{inp.type.toUpperCase()}</span>
                            </div>
                            <div className="text-lg font-bold text-white">{formatSats(inp.sats)}</div>
                        </div>
                    ))}
                    <div className="mt-4 pt-4 border-t border-gray-700 text-right">
                        <p className="text-sm text-gray-400">Total In</p>
                        <p className="text-xl font-bold text-green-400 font-mono">{formatSats(totalIn)}</p>
                    </div>
                </div>

                {}
                <div className="hidden md:flex flex-col justify-center items-center px-4 relative">
                    <div className="w-16 h-1 border-b-2 border-dashed border-gray-500 mb-8 absolute top-[40%]"></div>
                    <div className="bg-gray-800 rounded-full p-3 border border-gray-600 z-10 relative shadow-[0_0_15px_rgba(247,147,26,0.2)]">
                        <IconArrowRight size={28} color="#f7931a" />
                    </div>
                </div>

                {}
                <div className="flex-1 space-y-4 relative">
                    <h4 className="text-sm uppercase tracking-widest text-gray-500 font-semibold mb-2">Destinations (Outputs)</h4>
                    {outputs.map((out, idx) => (
                        <div key={idx} className="bg-gray-800 border border-gray-600 p-4 rounded-lg relative hover:border-btc transition-colors z-10">
                            <div className="flex justify-between items-center mb-1">
                                <span className="font-mono text-xs text-gray-400">{out.label}</span>
                                <span className="text-xs bg-gray-700 px-2 py-1 rounded text-gray-300">{out.type.toUpperCase()}</span>
                            </div>
                            <div className="text-lg font-bold text-white">{formatSats(out.sats)}</div>
                        </div>
                    ))}

                    {}
                    <div className="bg-gray-800/60 border border-amber-600/50 p-4 rounded-lg relative mt-6 border-dashed">
                        <div className="flex justify-between items-center mb-1">
                            <span className="font-mono text-xs text-amber-500">Network Fee</span>
                        </div>
                        <div className="text-lg font-bold text-amber-500">{formatSats(fee)}</div>
                    </div>

                    <div className="mt-4 pt-4 border-t border-gray-700 text-right">
                        <p className="text-sm text-gray-400">Total Out + Fee</p>
                        <p className="text-xl font-bold text-red-400 font-mono">{formatSats(totalOut + fee)}</p>
                    </div>
                </div>
            </div>
        </div>
    );
};

const WeightDisplay = ({ tx }) => {
    return (
        <div className="glass-panel p-6 mt-6">
            <h3 className="text-xl font-bold mb-4 text-gray-200">Transaction Size & Cost</h3>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                <div>
                    <p className="text-sm text-gray-400 mb-1">VBytes</p>
                    <p className="text-2xl font-mono text-white">{tx.vbytes} <span className="text-sm text-gray-500">vB</span></p>
                    <p className="text-xs text-gray-500 mt-1">Virtual Size</p>
                </div>
                <div>
                    <p className="text-sm text-gray-400 mb-1">Fee Rate</p>
                    <p className="text-2xl font-mono text-white">{tx.fee_rate_sat_vb} <span className="text-sm text-gray-500">sat/vB</span></p>
                    <p className="text-xs text-gray-500 mt-1">Cost per byte</p>
                </div>
                <div>
                    <p className="text-sm text-gray-400 mb-1">Total Weight</p>
                    <p className="text-2xl font-mono text-white">{tx.weight} <span className="text-sm text-gray-500">WU</span></p>
                    <p className="text-xs text-gray-500 mt-1">Weight Units</p>
                </div>
            </div>

            {tx.segwit_savings && (
                <div className="mt-8 border-t border-gray-700 pt-6">
                    <h4 className="text-md font-semibold text-btc mb-3">SegWit Discount Applied</h4>
                    <p className="text-sm text-gray-300 mb-4">Because this transaction uses Segregated Witness, the signature (witness) data is discounted inside the block.</p>

                    <div className="relative h-8 bg-gray-800 rounded-full overflow-hidden border border-gray-600 flex">
                        <div className="bg-blue-500 flex items-center px-3 text-xs font-bold font-mono h-full" style={{ width: `${Math.max(10, (tx.segwit_savings.weight_actual / tx.segwit_savings.weight_if_legacy) * 100)}%` }}>
                            {tx.segwit_savings.weight_actual} WU
                        </div>
                        <div className="bg-gray-700/50 flex-1 flex items-center px-3 text-xs text-gray-400 font-mono italic h-full justify-end border-l border-dashed border-gray-500">
                            Saved {tx.segwit_savings.savings_pct}%
                        </div>
                    </div>
                    <p className="text-xs text-right mt-2 text-gray-500">Without SegWit: {tx.segwit_savings.weight_if_legacy} WU</p>
                </div>
            )}
        </div>
    )
}

const App = () => {
    const [view, setView] = useState("input");
    const [report, setReport] = useState(null);
    const [error, setError] = useState(null);

    const [jsonInput, setJsonInput] = useState("");
    const [isBlockMode, setIsBlockMode] = useState(false);

    const blkRef = useRef();
    const revRef = useRef();
    const xorRef = useRef();

    const doAnalyzeJSON = async () => {
        try {
            setView("loading");
            setError(null);

            let parsed;
            try {
                parsed = JSON.parse(jsonInput);
            } catch (e) {
                throw new Error("Invalid JSON format in textarea");
            }

            const res = await fetch("/api/analyze", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: jsonInput
            });

            const data = await res.json();
            if (!data.ok) throw new Error((data.error && data.error.message) ? data.error.message : "Analysis failed");

            setReport(data);
            setView("tx_report");
        } catch (err) {
            setError(err.message);
            setView("input");
        }
    }

    const doAnalyzeBlockFiles = async (e) => {
        e.preventDefault();
        try {
            setView("loading");
            setError(null);

            const fd = new FormData();
            if (blkRef.current && blkRef.current.files && blkRef.current.files[0]) fd.append("blk", blkRef.current.files[0]);
            if (revRef.current && revRef.current.files && revRef.current.files[0]) fd.append("rev", revRef.current.files[0]);
            if (xorRef.current && xorRef.current.files && xorRef.current.files[0]) fd.append("xor", xorRef.current.files[0]);

            if (!fd.has("blk") || !fd.has("rev") || !fd.has("xor")) {
                throw new Error("Must provide blk, rev, and xor files");
            }

            const res = await fetch("/api/analyze", {
                method: "POST",
                body: fd
            });

            const data = await res.json();
            if (!data.ok) throw new Error((data.error && data.error.message) ? data.error.message : "Block Analysis failed");

            setReport(data);
            setView("block_report");
        } catch (err) {
            setError(err.message);
            setView("input");
        }
    }

    const resetApp = () => {
        setReport(null);
        setError(null);
        setView("input");
    }

    return (
        <div className="max-w-5xl mx-auto px-4 py-8 pb-32">

            {}
            <header className="flex justify-between items-center mb-12 border-b border-gray-800 pb-6">
                <div className="flex items-center space-x-3" onClick={resetApp} style={{ cursor: "pointer" }}>
                    <div className="w-10 h-10 bg-btc rounded-xl flex items-center justify-center shadow-[0_0_20px_rgba(247,147,26,0.5)]">
                        <span className="font-bold text-xl text-white">₿</span>
                    </div>
                    <div>
                        <h1 className="text-2xl font-bold tracking-tight text-white">Chain Lens</h1>
                        <p className="text-xs text-gray-400 tracking-wider uppercase font-semibold mt-1">Bitcoin Visualizer</p>
                    </div>
                </div>
                {view !== "input" && (
                    <button onClick={resetApp} className="text-sm font-medium text-gray-400 hover:text-white transition-colors">
                        ← Try Another
                    </button>
                )}
            </header>

            {}
            {error && (
                <div className="bg-red-900/40 border border-red-500/50 p-4 rounded-xl mb-8 flex items-start space-x-3 glass-panel">
                    <IconAlertTriangle color="#ef4444" className="mt-0.5" />
                    <div>
                        <h4 className="font-bold text-red-400">Analysis Error</h4>
                        <p className="text-sm text-red-200 mt-1">{error}</p>
                    </div>
                </div>
            )}

            {}
            {view === "input" && (
                <div className="animate-fade-in-up">
                    <div className="glass-panel p-8">
                        <div className="flex space-x-4 mb-8 border-b border-gray-700">
                            <button
                                className={`pb-4 px-2 font-medium text-sm transition-colors border-b-2 ${!isBlockMode ? 'border-btc text-white' : 'border-transparent text-gray-500 hover:text-gray-300'}`}
                                onClick={() => setIsBlockMode(false)}
                            >
                                Single Transaction
                            </button>
                            <button
                                className={`pb-4 px-2 font-medium text-sm transition-colors border-b-2 ${isBlockMode ? 'border-btc text-white' : 'border-transparent text-gray-500 hover:text-gray-300'}`}
                                onClick={() => setIsBlockMode(true)}
                            >
                                Raw Block Data
                            </button>
                        </div>

                        {!isBlockMode ? (
                            <div>
                                <h3 className="text-lg font-bold mb-2">Paste Fixture JSON</h3>
                                <p className="text-sm text-gray-400 mb-4">Paste the raw transaction and prevouts to generate a clear report.</p>
                                <textarea
                                    className="w-full h-48 bg-gray-900 border border-gray-700 rounded-lg p-4 font-mono text-sm text-gray-300 mb-6 focus:border-btc focus:ring-1 focus:ring-btc outline-none transition-all placeholder-gray-600"
                                    placeholder='{"raw_tx": "0200...", "prevouts": [...]}'
                                    value={jsonInput}
                                    onChange={(e) => setJsonInput(e.target.value)}
                                ></textarea>
                                <button className="w-full btn-primary py-3 rounded-lg font-bold shadow-lg" onClick={doAnalyzeJSON}>
                                    Analyze Transaction
                                </button>
                            </div>
                        ) : (
                            <form onSubmit={doAnalyzeBlockFiles}>
                                <h3 className="text-lg font-bold mb-2">Upload Core Files</h3>
                                <p className="text-sm text-gray-400 mb-6">Upload the blk, rev, and xor files to process full blocks.</p>

                                <div className="space-y-4 mb-8">
                                    <div>
                                        <label className="block text-sm font-medium text-gray-400 mb-1">Block Data (.dat)</label>
                                        <input type="file" ref={blkRef} className="block w-full text-sm text-gray-400 file:mr-4 file:py-2 file:px-4 file:rounded-full file:border-0 file:text-sm file:bg-gray-700 file:text-white hover:file:bg-gray-600" />
                                    </div>
                                    <div>
                                        <label className="block text-sm font-medium text-gray-400 mb-1">Undo Data (rev.dat)</label>
                                        <input type="file" ref={revRef} className="block w-full text-sm text-gray-400 file:mr-4 file:py-2 file:px-4 file:rounded-full file:border-0 file:text-sm file:bg-gray-700 file:text-white hover:file:bg-gray-600" />
                                    </div>
                                    <div>
                                        <label className="block text-sm font-medium text-gray-400 mb-1">XOR Key (xor.dat)</label>
                                        <input type="file" ref={xorRef} className="block w-full text-sm text-gray-400 file:mr-4 file:py-2 file:px-4 file:rounded-full file:border-0 file:text-sm file:bg-gray-700 file:text-white hover:file:bg-gray-600" />
                                    </div>
                                </div>

                                <button type="submit" className="w-full btn-primary py-3 rounded-lg font-bold shadow-lg">
                                    Analyze Block
                                </button>
                            </form>
                        )}
                    </div>
                </div>
            )}

            {}
            {view === "loading" && (
                <div className="flex flex-col items-center justify-center py-32 animate-fade-in-up">
                    <div className="w-16 h-16 border-4 border-gray-700 border-t-btc rounded-full animate-spin"></div>
                    <p className="mt-6 text-gray-400 font-medium tracking-wide">Crunching binary data...</p>
                </div>
            )}

            {}
            {view === "tx_report" && report && (
                <div className="animate-fade-in-up space-y-8">

                    {}
                    <div className="glass-panel p-6 flex flex-col md:flex-row justify-between md:items-center border-l-4 border-l-btc">
                        <div>
                            <h2 className="text-2xl font-bold font-mono tracking-tight text-white mb-1">
                                {truncateHex(report.txid, 8)}
                            </h2>
                            <p className="text-xs text-gray-400 font-mono tracking-wider break-all">{report.txid}</p>
                            <div className="mt-3 flex space-x-2">
                                {report.segwit && <span className="bg-blue-900/60 text-blue-300 text-xs px-2 py-1 rounded font-medium border border-blue-700/50">SegWit Enabled</span>}
                                {report.rbf_signaling && <span className="bg-amber-900/60 text-amber-300 text-xs px-2 py-1 rounded font-medium border border-amber-700/50">RBF Signal (Replaceable)</span>}
                                <span className="bg-gray-800 text-gray-300 text-xs px-2 py-1 rounded font-medium border border-gray-700/50">Version {report.version}</span>
                            </div>
                        </div>

                        <div className="mt-6 md:mt-0 bg-gray-900/50 p-4 rounded-lg text-right border border-gray-700 md:min-w-[200px]">
                            <p className="text-xs text-gray-500 uppercase font-bold tracking-widest mb-1">Network Fee</p>
                            <p className="text-3xl font-bold font-mono text-white tracking-tight">{report.fee_sats.toLocaleString()} <span className="text-lg text-gray-500">sats</span></p>
                            <p className="text-xs font-mono text-gray-400 mt-1">{report.fee_rate_sat_vb} sat/vB</p>
                        </div>
                    </div>

                    {}
                    {(report.warnings && report.warnings.length > 0) && (
                        <div className="bg-amber-900/20 border border-amber-500/30 p-4 rounded-xl flex flex-col space-y-2">
                            <div className="flex items-center space-x-2 mb-2">
                                <IconAlertTriangle color="#f59e0b" size={20} />
                                <h3 className="text-amber-500 font-bold">Transaction Warnings</h3>
                            </div>
                            {report.warnings.map((w, i) => (
                                <div key={i} className="text-sm text-amber-200/80 bg-amber-950/40 px-3 py-2 rounded font-mono border border-amber-500/20">
                                    • {w.code.replace(/_/g, " ")}
                                </div>
                            ))}
                        </div>
                    )}

                    {}
                    <FlowDiagram tx={report} />

                    {}
                    <WeightDisplay tx={report} />

                    {}
                    <div className="mt-12 space-y-4 pt-8 border-t border-gray-800">
                        <h3 className="text-lg font-bold text-gray-400 mb-4 px-2">Technical Details</h3>

                        <Collapsible title={`Inputs Details Deep Dive (${report.vin.length})`} icon={<IconFileJson size={18} />}>
                            {report.vin.map((vin, i) => (
                                <div key={i} className="mb-6 pb-6 border-b border-gray-700 last:border-0">
                                    <div className="text-white font-bold mb-2">Input #{i} — {truncateHex(vin.txid, 8)}:{vin.vout}</div>
                                    <table className="w-full text-left border-collapse">
                                        <tbody>
                                            <tr className="border-b border-gray-800"><th className="py-2 text-gray-500 w-32">Sequence</th><td>0x{vin.sequence.toString(16)}</td></tr>
                                            <tr className="border-b border-gray-800"><th className="py-2 text-gray-500">Script Type</th><td><span className="bg-gray-700 px-2 py-1 rounded text-xs">{vin.script_type}</span></td></tr>
                                            <tr className="border-b border-gray-800"><th className="py-2 text-gray-500">Timelock</th><td>{vin.relative_timelock.enabled ? `${vin.relative_timelock.value} ${vin.relative_timelock.type}` : "None"}</td></tr>
                                            <tr className="border-b border-gray-800">
                                                <th className="py-2 text-gray-500 align-top pt-3">Script ASM</th>
                                                <td className="pt-2">
                                                    <pre className="p-3 rounded text-green-400 whitespace-pre-wrap text-xs">{vin.script_asm || "Empty"}</pre>
                                                </td>
                                            </tr>
                                            {vin.witness && vin.witness.length > 0 && (
                                                <tr>
                                                    <th className="py-2 text-gray-500 align-top pt-3">Witness Stack</th>
                                                    <td className="pt-2">
                                                        <div className="flex flex-col space-y-2">
                                                            {vin.witness.map((w, wi) => (
                                                                <pre key={wi} className="p-2 bg-gray-900 border border-gray-700 rounded text-blue-300 text-xs break-all">{w || "<empty>"}</pre>
                                                            ))}
                                                        </div>
                                                    </td>
                                                </tr>
                                            )}
                                        </tbody>
                                    </table>
                                </div>
                            ))}
                        </Collapsible>

                        <Collapsible title={`Outputs Details Deep Dive (${report.vout.length})`} icon={<IconFileJson size={18} />}>
                            {report.vout.map((vout, i) => (
                                <div key={i} className="mb-6 pb-6 border-b border-gray-700 last:border-0">
                                    <div className="text-white font-bold mb-2">Output #{vout.n} — {formatSats(vout.value_sats)}</div>
                                    <table className="w-full text-left border-collapse">
                                        <tbody>
                                            <tr className="border-b border-gray-800"><th className="py-2 text-gray-500 w-32">Type</th><td><span className="bg-gray-700 px-2 py-1 rounded text-xs">{vout.script_type}</span></td></tr>
                                            {vout.address && <tr className="border-b border-gray-800"><th className="py-2 text-gray-500">Address</th><td className="text-yellow-400">{vout.address}</td></tr>}
                                            {vout.op_return_data_utf8 && <tr className="border-b border-gray-800"><th className="py-2 text-gray-500">Data (UTF8)</th><td className="text-green-300">"{vout.op_return_data_utf8}"</td></tr>}
                                            <tr>
                                                <th className="py-2 text-gray-500 align-top pt-3">Script ASM</th>
                                                <td className="pt-2">
                                                    <pre className="p-3 bg-gray-900 border border-gray-700 rounded text-pink-400 whitespace-pre-wrap text-xs">{vout.script_asm}</pre>
                                                </td>
                                            </tr>
                                        </tbody>
                                    </table>
                                </div>
                            ))}
                        </Collapsible>

                        <Collapsible title="Raw API JSON Response" defaultOpen={false} icon={<IconFileJson size={18} />}>
                            <pre className="p-4 text-xs text-gray-300">{JSON.stringify(report, null, 2)}</pre>
                        </Collapsible>
                    </div>

                </div>
            )}

            {}
            {view === "block_report" && report && (
                <div className="animate-fade-in-up space-y-6">
                    <div className="glass-panel p-6 border-l-4 border-l-purple-500">
                        <h2 className="text-xl font-bold font-mono text-white mb-2">Block Parsed Successfully</h2>
                        <h3 className="text-sm font-mono text-purple-400 mb-6 break-all">{report.block_header.block_hash}</h3>

                        <div className="grid grid-cols-2 md:grid-cols-4 gap-6 tracking-wide">
                            <div className="bg-gray-800/80 p-4 rounded-xl border border-gray-700/50">
                                <p className="text-xs text-gray-500 uppercase font-bold mb-1">Tx Count</p>
                                <p className="text-2xl font-bold text-white font-mono">{report.tx_count.toLocaleString()}</p>
                            </div>
                            <div className="bg-gray-800/80 p-4 rounded-xl border border-gray-700/50">
                                <p className="text-xs text-gray-500 uppercase font-bold mb-1">Block Height</p>
                                <p className="text-2xl font-bold text-white font-mono">{report.coinbase.bip34_height.toLocaleString()}</p>
                            </div>
                            <div className="bg-gray-800/80 p-4 rounded-xl border border-gray-700/50">
                                <p className="text-xs text-gray-500 uppercase font-bold mb-1">Total Fees</p>
                                <p className="text-xl font-bold text-amber-400 font-mono">{formatSats(report.block_stats.total_fees_sats)}</p>
                            </div>
                            <div className="bg-gray-800/80 p-4 rounded-xl border border-gray-700/50">
                                <p className="text-xs text-gray-500 uppercase font-bold mb-1">Avg Fee Rate</p>
                                <p className="text-xl font-bold text-green-400 font-mono">{report.block_stats.avg_fee_rate_sat_vb} s/vB</p>
                            </div>
                        </div>
                    </div>

                    <div className="glass-panel p-6">
                        <h3 className="text-lg font-bold mb-4">Script Types Used</h3>
                        <div className="flex flex-wrap gap-2">
                            {Object.entries(report.block_stats.script_type_summary).sort((a, b) => b[1] - a[1]).map(([type, count]) => (
                                <div key={type} className="bg-gray-800 border border-gray-700 px-4 py-2 rounded-lg flex space-x-3 items-center">
                                    <span className="font-mono text-sm text-gray-400 uppercase">{type}</span>
                                    <span className="font-bold text-white">{count}</span>
                                </div>
                            ))}
                        </div>
                    </div>

                    <Collapsible title="Raw Block JSON Response" icon={<IconFileJson size={18} />}>
                        <pre className="p-4 text-xs text-gray-300">{JSON.stringify(report, null, 2)}</pre>
                    </Collapsible>
                </div>
            )}

        </div>
    );
};

ReactDOM.render(<App />, document.getElementById('root'));
