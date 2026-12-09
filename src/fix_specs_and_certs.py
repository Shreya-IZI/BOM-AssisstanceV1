import re

with open('index.html', 'r', encoding='utf-8') as f:
    text = f.read()

# 1. Add JSZip CDN in <head> right after pdf.min.js for .docx extraction
old_head = '<script src="https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.min.js"></script>'
new_head = '''<script src="https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.min.js"></script>
    <script src="https://cdnjs.cloudflare.com/ajax/libs/jszip/3.10.1/jszip.min.js"></script>'''
assert old_head in text, "old_head not found"
if 'jszip.min.js' not in text:
    text = text.replace(old_head, new_head, 1)

# 2. Add Technical Specifications panel inside #analysisContainer and rename Bucket 4 to Certificates & Required Docs
old_grid_marker = '<!-- 4 Buckets Grid: Hardware, Commercial Obligations, Testing & SLAs, Mandatory Docs -->'
new_tech_panel_and_marker = '''<!-- Extracted Technical Specifications Panel -->
                <div class="data-panel" style="border-left: 3px solid #7c3aed; margin-bottom:16px;">
                    <div class="panel-heading" style="background:#faf5ff;">
                        <span class="panel-title" style="color:#6d28d9;"><i class="fas fa-microchip" style="margin-right:6px;"></i>Extracted Technical Specifications &amp; Performance Parameters</span>
                        <span id="badgeTechSpecs" class="badge badge-gray">0 Specs</span>
                    </div>
                    <div class="panel-body" style="padding:0; max-height:340px; overflow-y:auto;">
                        <table class="enterprise-table">
                            <thead>
                                <tr>
                                    <th style="width:26%;">Specification Parameter</th>
                                    <th>Extracted Requirement / Value from Document</th>
                                    <th style="width:14%; text-align:right;">Status</th>
                                </tr>
                            </thead>
                            <tbody id="techSpecsList"></tbody>
                        </table>
                    </div>
                </div>

                <!-- 4 Buckets Grid: Hardware, Commercial Obligations, Testing & SLAs, Mandatory Docs -->'''

assert old_grid_marker in text, "old_grid_marker not found"
if 'id="techSpecsList"' not in text:
    text = text.replace(old_grid_marker, new_tech_panel_and_marker, 1)

old_docs_title = '<span class="panel-title">4. Required Documents</span>'
new_docs_title = '<span class="panel-title" style="color:#0369a1;"><i class="fas fa-certificate" style="margin-right:6px;"></i>4. Certificates &amp; Required Docs</span>'
assert old_docs_title in text, "old_docs_title not found"
text = text.replace(old_docs_title, new_docs_title, 1)

# 3. Improve cleanSnippetText length limit (85 -> 140)
old_clean = 'return cleaned.length > 85 ? cleaned.substring(0, 85) + \'...\' : cleaned;'
new_clean = 'return cleaned.length > 140 ? cleaned.substring(0, 140) + \'...\' : cleaned;'
assert old_clean in text, "old_clean not found"
text = text.replace(old_clean, new_clean, 1)

# 4. Improve processDualFile + extractTextFromPDF (line reconstruction by Y coordinate + .docx/.doc support)
old_pdf_and_dual = '''        async function processDualFile(file, type) {
            const statusDiv = document.getElementById(type === 'tender' ? 'fileUploadStatusTender' : 'fileUploadStatusTech');
            statusDiv.style.display = 'block';
            statusDiv.innerText = "Ingesting " + file.name + "...";

            try {
                let extractedText = "";
                if (file.name.toLowerCase().endsWith('.pdf')) {
                    extractedText = await extractTextFromPDF(file);
                } else {
                    extractedText = await new Promise((res, rej) => {
                        const reader = new FileReader();
                        reader.onload = (evt) => res(evt.target.result);
                        reader.onerror = rej;
                        reader.readAsText(file);
                    });
                }

                if (type === 'tender') {
                    tenderDocText = extractedText;
                    statusDiv.innerText = "[✓] Loaded Tender: " + file.name + " (" + Math.round(file.size/1024) + " KB)";
                } else {
                    techSpecText = extractedText;
                    statusDiv.innerText = "[✓] Loaded Tech Specs: " + file.name + " (" + Math.round(file.size/1024) + " KB)";
                }

                const combined = [
                    tenderDocText ? ("=== SECTION 1: COMMERCIAL TENDER DOCUMENT ===\\n" + tenderDocText) : "",
                    techSpecText ? ("=== SECTION 2: TECHNICAL SPECIFICATIONS & PARAMETERS ===\\n" + techSpecText) : ""
                ].filter(Boolean).join("\\n\\n");

                document.getElementById('specInput').value = combined;
                updateCharCount();
                executeAnalysis();
            } catch (err) {
                console.error('File parsing error:', err);
                statusDiv.innerText = "Error parsing " + file.name;
            }
        }'''

new_pdf_and_dual = '''        async function extractTextFromDOCX(file) {
            if (!window.JSZip) {
                // Fallback printable text extraction if JSZip CDN is blocked/offline
                const raw = await file.text();
                return (raw.match(/[\\x20-\\x7E]{6,}/g) || []).join("\\n");
            }
            const arrayBuffer = await file.arrayBuffer();
            const zip = await JSZip.loadAsync(arrayBuffer);
            const docXmlFile = zip.file("word/document.xml");
            if (!docXmlFile) throw new Error("Invalid DOCX: word/document.xml missing");
            const xmlStr = await docXmlFile.async("string");
            const parser = new DOMParser();
            const xmlDoc = parser.parseFromString(xmlStr, "application/xml");
            const paragraphs = xmlDoc.getElementsByTagName("w:p");
            const lines = [];
            for (let i = 0; i < paragraphs.length; i++) {
                const texts = paragraphs[i].getElementsByTagName("w:t");
                let line = "";
                for (let j = 0; j < texts.length; j++) {
                    line += texts[j].textContent || "";
                }
                if (line.trim()) lines.push(line.trim());
            }
            return lines.join("\\n");
        }

        async function processDualFile(file, type) {
            const statusDiv = document.getElementById(type === 'tender' ? 'fileUploadStatusTender' : 'fileUploadStatusTech');
            statusDiv.style.display = 'block';
            statusDiv.innerText = "Ingesting " + file.name + "...";

            try {
                let extractedText = "";
                const lowerName = file.name.toLowerCase();
                if (lowerName.endsWith('.pdf')) {
                    extractedText = await extractTextFromPDF(file);
                } else if (lowerName.endsWith('.docx')) {
                    extractedText = await extractTextFromDOCX(file);
                } else if (lowerName.endsWith('.doc')) {
                    const raw = await file.text();
                    extractedText = (raw.match(/[a-zA-Z0-9\\s,.:;\\-/_()%°±+]{6,}/g) || []).join("\\n");
                } else {
                    extractedText = await new Promise((res, rej) => {
                        const reader = new FileReader();
                        reader.onload = (evt) => res(evt.target.result);
                        reader.onerror = rej;
                        reader.readAsText(file);
                    });
                }

                if (!extractedText || extractedText.trim().length < 20) {
                    statusDiv.style.color = '#b45309';
                    statusDiv.innerText = "[!] " + file.name + " yielded very little selectable text (scanned image PDF?). Paste specs below if needed.";
                } else {
                    statusDiv.style.color = '#059669';
                    if (type === 'tender') {
                        tenderDocText = extractedText;
                        statusDiv.innerText = "[✓] Loaded Tender: " + file.name + " (" + Math.round(file.size/1024) + " KB)";
                    } else {
                        techSpecText = extractedText;
                        statusDiv.innerText = "[✓] Loaded Tech Specs: " + file.name + " (" + Math.round(file.size/1024) + " KB)";
                    }
                }

                if (type === 'tender' && !tenderDocText) tenderDocText = extractedText;
                if (type === 'tech' && !techSpecText) techSpecText = extractedText;

                const combined = [
                    tenderDocText ? ("=== SECTION 1: COMMERCIAL TENDER DOCUMENT ===\\n" + tenderDocText) : "",
                    techSpecText ? ("=== SECTION 2: TECHNICAL SPECIFICATIONS & PARAMETERS ===\\n" + techSpecText) : ""
                ].filter(Boolean).join("\\n\\n");

                document.getElementById('specInput').value = combined;
                updateCharCount();
                if (combined.trim().length > 0) executeAnalysis();
            } catch (err) {
                console.error('File parsing error:', err);
                statusDiv.style.color = '#dc2626';
                statusDiv.innerText = "Error parsing " + file.name + ": " + (err.message || "Unsupported format");
            }
        }'''

assert old_pdf_and_dual in text, "old_pdf_and_dual not found"
text = text.replace(old_pdf_and_dual, new_pdf_and_dual, 1)

old_extract_pdf = '''        async function extractTextFromPDF(file) {
            if (!window.pdfjsLib) throw new Error("PDF parser unavailable");
            const arrayBuffer = await file.arrayBuffer();
            const pdf = await pdfjsLib.getDocument({ data: arrayBuffer }).promise;
            let fullText = "";
            for (let i = 1; i <= pdf.numPages; i++) {
                const page = await pdf.getPage(i);
                const textContent = await page.getTextContent();
                fullText += textContent.items.map(item => item.str).join(" ") + "\\n";
            }
            return fullText;
        }'''

new_extract_pdf = '''        async function extractTextFromPDF(file) {
            if (!window.pdfjsLib) throw new Error("PDF parser unavailable");
            const arrayBuffer = await file.arrayBuffer();
            const pdf = await pdfjsLib.getDocument({ data: arrayBuffer }).promise;
            let fullText = "";
            for (let i = 1; i <= pdf.numPages; i++) {
                const page = await pdf.getPage(i);
                const textContent = await page.getTextContent();
                // Group text items into visual lines by Y-coordinate so line-level specs & certificates parse cleanly
                const rows = [];
                let currentRow = null;
                textContent.items.forEach(item => {
                    const str = (item.str || "").trim();
                    if (!str) return;
                    const y = item.transform ? item.transform[5] : 0;
                    const x = item.transform ? item.transform[4] : 0;
                    if (!currentRow || Math.abs(currentRow.y - y) > 4.5) {
                        currentRow = { y, items: [{ x, str }] };
                        rows.push(currentRow);
                    } else {
                        currentRow.items.push({ x, str });
                    }
                });
                rows.sort((a, b) => b.y - a.y);
                const pageLines = rows.map(r => {
                    r.items.sort((a, b) => a.x - b.x);
                    return r.items.map(it => it.str).join(" ");
                });
                fullText += pageLines.join("\\n") + "\\n";
            }
            return fullText;
        }'''

assert old_extract_pdf in text, "old_extract_pdf not found"
text = text.replace(old_extract_pdf, new_extract_pdf, 1)

# 5. Expand CATEGORIES with TECHNICAL_SPECS and CERTIFICATES, and broaden TECHNICAL_HARDWARE
old_categories = '''        const CATEGORIES = {
            TECHNICAL_HARDWARE: [
                { name: "Airframe Assembly", rx: /\\b(airframe|carbon\\s*fiber\\s*frame|drone\\s*frame|chassis)\\b/i },
                { name: "Propulsion Motor Units", rx: /\\b(bldc|brushless\\s*motor|propulsion\\s*motor|\\d{4}\\s*kv)\\b/i },
                { name: "Aerodynamic Propeller Sets", rx: /\\b(propeller|folding\\s*prop|\\bprops\\b)\\b/i },
                { name: "Electronic Speed Controllers (ESC)", rx: /\\b(esc|speed\\s*controller|4-in-1\\s*esc)\\b/i },
                { name: "Autopilot Flight Controller", rx: /\\b(autopilot|flight\\s*controller|pixhawk|cube\\s*orange|agam)\\b/i },
                { name: "Electro-Optical / IR Gimbal", rx: /\\b(gimbal|eo\\/?ir|thermal\\s*camera|lwir|night\\s*vision|optical\\s*zoom|day[-\\s]?night\\s*camera)\\b/i },
                { name: "GPS / NavIC Receiver", rx: /\\b(navic|gnss|rtk\\s*gps|anti[-\\s]?jam\\s*gps|crpa)\\b/i },
                { name: "Main Propulsion Battery Pack", rx: /\\b(lipo|li-ion|solid\\s*state\\s*battery|propulsion\\s*battery|\\d{4,6}\\s*mah)\\b/i },
                { name: "C2 Datalink & Ground Station", rx: /\\b(gcs|ground\\s*control|datalink|telemetry|radio\\s*controller|handheld\\s*gcs)\\b/i },
                { name: "Ordnance Release Mechanism", rx: /\\b(release\\s*mechanism|servo\\s*release|bomb\\s*drop|payload\\s*dropper)\\b/i },
                { name: "Field Balance Charger", rx: /\\b(balance\\s*charger|battery\\s*charger|smart\\s*charger)\\b/i },
                { name: "Military Transit Case (IP67)", rx: /\\b(transit\\s*case|ip67\\s*case|pelican\\s*case|transport\\s*case|hard\\s*case)\\b/i },
                { name: "Maintenance & Tool Kit", rx: /\\b(maintenance\\s*kit|tool\\s*kit|spares\\s*kit|field\\s*repair\\s*kit)\\b/i },
                { name: "Technical Manuals & Logbook", rx: /\\b(technical\\s*manual|operator\\s*manual|maintenance\\s*manual|log\\s*book|user\\s*manual)\\b/i }
            ]
        };'''

new_categories = '''        const CATEGORIES = {
            TECHNICAL_HARDWARE: [
                { name: "Airframe Assembly", rx: /\\b(airframe|carbon\\s*fiber\\s*frame|drone\\s*frame|chassis|quadcopter\\s*frame|hexacopter\\s*frame|\\bframe\\b)\\b/i },
                { name: "Propulsion Motor Units", rx: /\\b(bldc|brushless\\s*motor|propulsion\\s*motor|motors?|\\d{3,4}\\s*kv)\\b/i },
                { name: "Aerodynamic Propeller Sets", rx: /\\b(propellers?|folding\\s*prop|prop\\s*set|props)\\b/i },
                { name: "Electronic Speed Controllers (ESC)", rx: /\\b(escs?|speed\\s*controllers?|4-in-1\\s*esc)\\b/i },
                { name: "Autopilot Flight Controller", rx: /\\b(autopilot|flight\\s*controller|pixhawk|cube\\s*orange|agam|\\bfc\\b)\\b/i },
                { name: "Electro-Optical / IR Gimbal", rx: /\\b(gimbal|eo\\/?ir|thermal\\s*camera|lwir|night\\s*vision|optical\\s*zoom|day[-\\s]?night\\s*camera|fpv\\s*camera|camera)\\b/i },
                { name: "GPS / NavIC Receiver", rx: /\\b(navic|gnss|rtk\\s*gps|anti[-\\s]?jam\\s*gps|crpa|gps\\s*module|gps)\\b/i },
                { name: "Main Propulsion Battery Pack", rx: /\\b(lipo|li-ion|solid\\s*state\\s*battery|propulsion\\s*battery|battery\\s*pack|batteries|battery|\\d{4,6}\\s*mah)\\b/i },
                { name: "C2 Datalink & Ground Station", rx: /\\b(gcs|ground\\s*control|datalink|data\\s*link|telemetry|radio\\s*controller|handheld\\s*gcs|vtx|video\\s*transmitter|receiver)\\b/i },
                { name: "Ordnance / Payload Release Mechanism", rx: /\\b(release\\s*mechanism|servo\\s*release|bomb\\s*drop|payload\\s*dropper|payload\\s*holder)\\b/i },
                { name: "Field Balance Charger", rx: /\\b(balance\\s*charger|battery\\s*charger|smart\\s*charger|charger)\\b/i },
                { name: "Military Transit Case (IP67)", rx: /\\b(transit\\s*case|ip67\\s*case|pelican\\s*case|transport\\s*case|hard\\s*case|carrying\\s*case)\\b/i },
                { name: "Maintenance & Tool Kit", rx: /\\b(maintenance\\s*kit|tool\\s*kit|tool\\s*set|spares\\s*kit|field\\s*repair\\s*kit|allied\\s*accessories)\\b/i },
                { name: "Technical Manuals & Logbook", rx: /\\b(technical\\s*manual|operator\\s*manual|maintenance\\s*manual|log\\s*book|user\\s*manual)\\b/i }
            ],
            TECHNICAL_SPECS: [
                { name: "Platform Type & Configuration", rx: /\\b(quadcopter|hexacopter|octocopter|vtol|fixed[-\\s]?wing|fpv\\s*drone|micro\\s*uav|mini\\s*uav|tactical\\s*uav|uav\\s*type|configuration)\\b/i },
                { name: "All-Up Weight (AUW / MTOW)", rx: /\\b(mtow|auw|all[-\\s]?up\\s*weight|take[-\\s]?off\\s*weight|max\\s*weight|drone\\s*weight|gross\\s*weight)\\b/i },
                { name: "Payload Capacity", rx: /\\b(payload\\s*capacity|max\\s*payload|useful\\s*payload|payload\\s*weight|carrying\\s*capacity)\\b/i },
                { name: "Flight Endurance / Time", rx: /\\b(endurance|flight\\s*time|hover\\s*time|loiter\\s*time|airborne\\s*time)\\b/i },
                { name: "Operational & Datalink Range", rx: /\\b(operating\\s*range|communication\\s*range|control\\s*range|telemetry\\s*range|los\\s*range|transmission\\s*range|datalink\\s*range|mission\\s*radius)\\b/i },
                { name: "Service Ceiling / Operating Altitude", rx: /\\b(altitude|service\\s*ceiling|agl\\b|amsl\\b|max\\s*height|climb\\s*rate)\\b/i },
                { name: "Speed & Wind Resistance", rx: /\\b(wind\\s*resistance|max\\s*wind|cruise\\s*speed|max\\s*speed|forward\\s*speed|knots|m\\/s)\\b/i },
                { name: "Operating Temperature Range", rx: /\\b(operating\\s*temp|temperature\\s*range|ambient\\s*temp|-\\d+\\s*°?c|\\+?\\d+\\s*°?c)\\b/i },
                { name: "Ingress Protection (IP Rating)", rx: /\\b(ip\\s*5\\d|ip\\s*6\\d|ingress\\s*protection|water\\s*resistant|dust\\s*proof|weather\\s*seal)\\b/i },
                { name: "RF Frequency & Encryption", rx: /\\b(frequency\\s*band|2\\.4\\s*ghz|5\\.8\\s*ghz|900\\s*mhz|1\\.4\\s*ghz|aes[-\\s]?(128|256)|encryption|fhss)\\b/i },
                { name: "Camera / Optical / Thermal Sensor", rx: /\\b(resolution|megapixel|\\d+mp|1080p|4k|optical\\s*zoom|digital\\s*zoom|thermal|lwir|640\\s*x\\s*512|fov\\b|sensor)\\b/i },
                { name: "Battery Capacity & Voltage", rx: /\\b(\\d{4,6}\\s*mah|\\d+s\\s*lipo|\\d+\\.\\d+\\s*v|watt[-\\s]?hour|\\bwh\\b|charging\\s*time)\\b/i },
                { name: "Dimensions / Wheelbase", rx: /\\b(wheelbase|diagonal\\s*size|dimensions|folded\\s*size|unfolded\\s*size|wingspan)\\b/i },
                { name: "Failsafe & Autonomous Modes", rx: /\\b(fail[-\\s]?safe|return\\s*to\\s*home|\\brth\\b|geo[-\\s]?fencing|waypoint|autonomous|obstacle\\s*avoidance)\\b/i }
            ],
            CERTIFICATES: [
                { name: "DGCA Type Certificate / UIN / NPNT", rx: /\\b(dgca|type\\s*certificate|\\buin\\b|\\bnpnt\\b|remote\\s*pilot\\s*certificate)\\b/i },
                { name: "WPC / ETA (Equipment Type Approval) / SACFA", rx: /\\b(wpc\\b|eta\\b|equipment\\s*type\\s*approval|wireless\\s*planning|sacfa)\\b/i },
                { name: "CEMILAC / DGAQA / DGQA / MIL-STD Certification", rx: /\\b(cemilac|dgaqa|dgqa|mil[-\\s]?std[-\\s]?\\d*|airworthiness)\\b/i },
                { name: "ISO Quality / Security Certification (ISO 9001/27001/AS9100)", rx: /\\b(iso\\s*\\d{4,5}|as\\s*9100)\\b/i },
                { name: "NABL / Environmental / EMI-EMC Lab Test Report", rx: /\\b(nabl|emi\\s*\\/?\\s*emc|environmental\\s*test|lab\\s*test\\s*report|ip\\s*[56]\\d\\s*certif)\\b/i },
                { name: "Battery Safety Certificate (UN 38.3 / BIS / MSDS)", rx: /\\b(un\\s*38\\.?3|\\bbis\\b|msds)\\b/i },
                { name: "CE / FCC / RoHS Compliance Certificate", rx: /\\b(\\bce\\b\\s*(?:certif|mark|compliant)|\\bfcc\\b|rohs)\\b/i },
                { name: "MoD Non-Chinese Origin Undertaking (Rule 144(xi))", rx: /\\b(china|chinese|land\\s*border|144\\s*\\(\\s*xi\\s*\\))\\b/i },
                { name: "Class-1 Local Supplier / Make in India (MII) Certificate", rx: /\\b(make\\s*in\\s*india|local\\s*content|class[-\\s]?1\\s*local)\\b/i },
                { name: "Certificate on Absence of Embedded Malicious Code", rx: /malicious\\s*code/i },
                { name: "IPv6 Technical Compliance Certificate", rx: /ipv6/i },
                { name: "OEM Authorization Certificate (MAF)", rx: /\\b(maf\\b|oem\\s*authorization|manufacturer\\s*authorization)\\b/i },
                { name: "3-Year Residual Market Life & Spares Undertaking", rx: /residual.*?(?:market|life)/i },
                { name: "OEM Warranty Certificate", rx: /warranty\\s*certificate/i },
                { name: "MSME / Udyam / DPIIT Startup / NSIC Certificate", rx: /\\b(msme|udyam|dpiit|startup\\s*india|nsic)\\b/i }
            ]
        };'''

assert old_categories in text, "old_categories not found"
text = text.replace(old_categories, new_categories, 1)

# 6. Update executeAnalysis to extract techSpecs and detectedCertificates + render them
old_exec_init = '''            const hardware = new Map();
            const testing = [];
            const docs = new Set(["PAN Card & GSTIN Certificate", "Cancelled Cheque & Bank EFT Mandate", "OEM Authorization Certificate (MAF)", "ISO 9001:2015 Accreditation", "3 Years Past Performance Proofs", "CA Certified Audited Balance Sheets"]);'''

new_exec_init = '''            const hardware = new Map();
            const techSpecs = new Map();
            const detectedCerts = new Map();
            const testing = [];
            const docs = new Set(["PAN Card & GSTIN Certificate", "Cancelled Cheque & Bank EFT Mandate", "OEM Authorization Certificate (MAF)", "ISO 9001:2015 Accreditation", "3 Years Past Performance Proofs", "CA Certified Audited Balance Sheets"]);'''

assert old_exec_init in text, "old_exec_init not found"
text = text.replace(old_exec_init, new_exec_init, 1)

old_step3 = '''            lines.forEach(line => {
                CATEGORIES.TECHNICAL_HARDWARE.forEach(hw => {
                    if (hw.rx.test(line) && !hardware.has(hw.name)) {
                        const cleanRef = cleanSnippetText(line);
                        if (cleanRef.length > 5) {
                            hardware.set(hw.name, cleanRef);
                        } else {
                            hardware.set(hw.name, "Mandatory Scope of Supply");
                        }
                    }
                });
            });
            setStep(3, 'done');'''

new_step3 = '''            lines.forEach(line => {
                // 3a. Hardware subsystems
                CATEGORIES.TECHNICAL_HARDWARE.forEach(hw => {
                    if (hw.rx.test(line) && !hardware.has(hw.name)) {
                        const cleanRef = cleanSnippetText(line);
                        hardware.set(hw.name, cleanRef.length > 5 ? cleanRef : "Mandatory Scope of Supply");
                    }
                });

                // 3b. Technical & Performance Specifications
                CATEGORIES.TECHNICAL_SPECS.forEach(sp => {
                    if (sp.rx.test(line) && !techSpecs.has(sp.name)) {
                        const cleanRef = cleanSnippetText(line);
                        if (cleanRef.length > 5) techSpecs.set(sp.name, cleanRef);
                    }
                });

                // 3c. Generic Key: Value technical spec lines with engineering units
                const kvMatch = line.match(/^([A-Za-z][A-Za-z0-9\\s\\-/()]{2,40})\\s*[:\\-]\\s*(.{2,100})$/);
                if (kvMatch && /\\b(\\d+(?:\\.\\d+)?\\s*(?:kg|g|gm|mm|cm|m|km|min|mins|hr|hrs|hour|hours|mah|wh|kv|ghz|mhz|mp|dbm|watts|w|v|a|°c|knots|m\\/s)|ip\\d\\d|aes|rtk|lipo|li-ion|4k|1080p)\\b/i.test(kvMatch[2])) {
                    const paramName = cleanSnippetText(kvMatch[1]);
                    const paramVal = cleanSnippetText(kvMatch[2]);
                    if (paramName.length >= 3 && paramVal.length >= 2 && !techSpecs.has(paramName)) {
                        techSpecs.set(paramName, paramVal);
                    }
                }

                // 3d. Certificates & Compliance Approvals
                CATEGORIES.CERTIFICATES.forEach(cert => {
                    if (cert.rx.test(line)) {
                        docs.add(cert.name);
                        if (!detectedCerts.has(cert.name)) {
                            detectedCerts.set(cert.name, cleanSnippetText(line));
                        }
                    }
                });

                // Dynamic fallback for any other certificate/undertaking/test-report line in the spec document
                if (/\\b(certificate|certification|undertaking|declaration|test\\s*report|approval|clearance)\\b/i.test(line) && !line.startsWith("Searched String")) {
                    const cleanCert = cleanSnippetText(line);
                    if (cleanCert.length > 8 && cleanCert.length < 145) {
                        // Avoid adding generic boilerplate if already mapped
                        let alreadyMapped = false;
                        detectedCerts.forEach((v, k) => { if (v === cleanCert) alreadyMapped = true; });
                        if (!alreadyMapped && detectedCerts.size < 20) {
                            const label = cleanCert.length > 65 ? cleanCert.substring(0, 62) + '...' : cleanCert;
                            if (!detectedCerts.has(label)) {
                                detectedCerts.set(label, cleanCert);
                                docs.add(label);
                            }
                        }
                    }
                }
            });
            setStep(3, 'done');'''

assert old_step3 in text, "old_step3 not found"
text = text.replace(old_step3, new_step3, 1)

# 7. Render techSpecsList and enhanced documentsList (highlighting detected certificates from doc)
old_hw_render = '''            // Hardware
            document.getElementById('badgeHw').innerText = hardware.size + " Items";
            const hwTable = document.getElementById('hardwareList');
            hwTable.innerHTML = '';
            hardware.forEach((ref, name) => {
                hwTable.innerHTML += `
                    <tr>
                        <td style="font-weight:600;">${name}</td>
                        <td style="color:#64748b; font-size:11px;">${ref}</td>
                        <td style="text-align:right;"><span class="badge badge-green">MANDATORY</span></td>
                    </tr>
                `;
            });'''

new_hw_render = '''            // Technical Specifications
            const tsBadge = document.getElementById('badgeTechSpecs');
            const tsTable = document.getElementById('techSpecsList');
            if (tsBadge) tsBadge.innerText = techSpecs.size + " Specs";
            if (tsTable) {
                tsTable.innerHTML = '';
                if (techSpecs.size === 0) {
                    tsTable.innerHTML = `
                        <tr>
                            <td colspan="3" style="text-align:center; padding:18px; color:#94a3b8; font-style:italic;">
                                No explicit technical parameters detected in this document. Upload a Technical Specification Sheet in Box 2 or paste specs above.
                            </td>
                        </tr>
                    `;
                } else {
                    techSpecs.forEach((val, param) => {
                        tsTable.innerHTML += `
                            <tr>
                                <td style="font-weight:700; color:#4c1d95;">${param}</td>
                                <td style="color:#334155; font-size:12px;">${val}</td>
                                <td style="text-align:right;"><span class="badge badge-green">EXTRACTED</span></td>
                            </tr>
                        `;
                    });
                }
            }

            // Hardware
            document.getElementById('badgeHw').innerText = hardware.size + " Items";
            const hwTable = document.getElementById('hardwareList');
            hwTable.innerHTML = '';
            if (hardware.size === 0) {
                hwTable.innerHTML = `
                    <tr>
                        <td colspan="3" style="text-align:center; padding:18px; color:#94a3b8; font-style:italic;">
                            No hardware subsystems explicitly matched. Check Technical Specifications above or proceed to Step 2 to select a drone BOM.
                        </td>
                    </tr>
                `;
            } else {
                hardware.forEach((ref, name) => {
                    hwTable.innerHTML += `
                        <tr>
                            <td style="font-weight:600;">${name}</td>
                            <td style="color:#64748b; font-size:11px;">${ref}</td>
                            <td style="text-align:right;"><span class="badge badge-green">MANDATORY</span></td>
                        </tr>
                    `;
                });
            }'''

assert old_hw_render in text, "old_hw_render not found"
text = text.replace(old_hw_render, new_hw_render, 1)

old_docs_render = '''            // Docs
            document.getElementById('badgeDocs').innerText = docs.size + " Docs";
            const dBox = document.getElementById('documentsList');
            dBox.innerHTML = '';
            docs.forEach(doc => {
                dBox.innerHTML += `
                    <label style="display:flex; align-items:center; gap:8px; margin-bottom:6px; cursor:pointer; font-size:12px;">
                        <input type="checkbox" style="border:1px solid #cbd5e1;">
                        <span>${doc}</span>
                    </label>
                `;
            });'''

new_docs_render = '''            // Certificates & Required Docs
            document.getElementById('badgeDocs').innerText = docs.size + " Docs";
            const dBox = document.getElementById('documentsList');
            dBox.innerHTML = '';
            if (detectedCerts.size > 0) {
                dBox.innerHTML += `<div style="font-size:10px; font-weight:800; color:#0369a1; text-transform:uppercase; letter-spacing:0.04em; margin-bottom:6px;">Certificates Detected in Uploaded Document (${detectedCerts.size})</div>`;
                detectedCerts.forEach((snippet, certName) => {
                    dBox.innerHTML += `
                        <label style="display:flex; align-items:flex-start; gap:8px; margin-bottom:8px; padding:6px 8px; background:#f0f9ff; border:1px solid #bae6fd; border-radius:4px; cursor:pointer; font-size:11px;">
                            <input type="checkbox" checked style="margin-top:2px; border:1px solid #0284c7;">
                            <div>
                                <div style="font-weight:700; color:#0c4a6e;">${certName} <span class="badge badge-green" style="font-size:9px; margin-left:4px;">DETECTED</span></div>
                                <div style="color:#475569; font-size:10px; margin-top:2px;">${snippet}</div>
                            </div>
                        </label>
                    `;
                });
                dBox.innerHTML += `<div style="font-size:10px; font-weight:700; color:#64748b; text-transform:uppercase; letter-spacing:0.04em; margin:10px 0 6px;">Standard Mandatory Submissions</div>`;
            }
            docs.forEach(doc => {
                if (detectedCerts.has(doc)) return;
                dBox.innerHTML += `
                    <label style="display:flex; align-items:center; gap:8px; margin-bottom:6px; cursor:pointer; font-size:12px;">
                        <input type="checkbox" style="border:1px solid #cbd5e1;">
                        <span>${doc}</span>
                    </label>
                `;
            });'''

assert old_docs_render in text, "old_docs_render not found"
text = text.replace(old_docs_render, new_docs_render, 1)

with open('index.html', 'w', encoding='utf-8') as f:
    f.write(text)

with open('VANA_Tender_App.html', 'w', encoding='utf-8') as f:
    f.write(text)

print("Successfully updated index.html and VANA_Tender_App.html with Technical Specs + Certificates extraction!")
