> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# Permission questions in Nepal: what is known and what must be asked

*Collected by a helper agent on 2026-12-24. Only point 7.4.3 of the radio policy was looked up a second time. Short version for use: [SETUP.md](SETUP.md).*

All pages were read on 2026-12-24. "checked" means the text was seen on the page or in the PDF. "search" means only in a search result. "guess" means our own reading of the text. This is not legal advice. Old laws may have been changed since; the regulator must confirm every point.

## Main points

1. The band 865-868 MHz is free of a frequency licence and fee for non-cellular IoT, but the policy forbids using it "in Backhaul/Backbone Network". A relay box that passes on data from many sensors could be read as backhaul. This is the most important question for the regulator.
2. An IoT network that is outdoors and connected to the internet needs an authorisation from the regulator, and each device type needs a type approval.
3. Starlink had no licence in Nepal at the last date we could find (end of October 2026). Do not plan with it.
4. Two companies hold a licence for satellite phones and similar services: Constellation (Thuraya) and iFour (Inmarsat). We found no licence holder for Iridium.
5. A false disaster alarm that leads to panic can be punished. Who may release an alarm must be agreed in writing with the authorities.

## 1. Type approval of radio equipment

- The regulator's document "TAP-04" (2016) says that type approval must be obtained before import or sale. (checked) https://www.nta.gov.np/uploads/contents/TAP-04%20(2016).pdf
- Only a local representative in Nepal, or a Nepali manufacturer, can apply. (checked, same PDF)
- The fee is NPR 1,000 for the first application. The usual time is 2 to 4 weeks after all papers are complete. (checked, same PDF)
- The first certificate is valid for 6 months. A later one is valid for 5 years. (checked, same PDF)
- Papers needed include radio, safety and EMC test reports, photos, a circuit or block diagram, a manual, a declaration of conformity and a letter of authority from the maker. (checked, same PDF)
- The list of equipment in TAP-04 names GSM, IMT, CDMA, GMPCS (satellite phone type devices) and short range devices at 2.4, 5.1 and 5.8 GHz. It does not name 865-868 MHz. (checked, same PDF)
- The later IoT framework (Decision 4967, dated 2079.12.17, about 31 March 2023) says that a type approval certificate "shall be obtained" for IoT/M2M devices. (checked) https://nta.gov.np/uploads/contents/Decision%20no%204967%20IOT%20M2M%20Regulatory%20framework.pdf
- A few samples for testing can be imported with a sample import authorisation. This needs a request letter, an invoice and the papers of a local company. (checked, TAP-04, section 9)
- The regulator's site lists TAP-04 among its procedures. (checked) https://www.nta.gov.np/page/procedure  A search result says it is marked "in force". (search) https://nta.gov.np/content/type-approval-working-procedure-tap-04-in-force

Ask NTA: Which procedure applies to a LoRa device for 865-868 MHz? Is a self-built box with approved radio modules one new product, or is the approval of each module enough? Are European (CE/RED) test reports accepted? Can a government office apply itself?

## 2. Use of 865-868 MHz

- The Radio Frequency Policy 2080, Schedule 4, sets 865-868 MHz aside for non-cellular IoT service. Use is not exclusive and not protected from interference. No frequency fee is charged. (checked) https://www.nta.gov.np/uploads/contents/Radio-Frequency-Policy-2080-English.pdf
- Schedule 4 is the list of bands "that does not require separate license for frequency use". (checked, same PDF)
- The table gives no power limit, no duty cycle and no channel plan for 865-868 MHz. The 1 W and 4 W EIRP limits in the table belong to 2.4 and 5 GHz. (checked, same PDF)
- Point 7.4.3 says: "Frequency mentioned in Schedule-4 cannot be used in Backhaul/Backbone Network." (checked, same PDF)
- A consultant's web page lists 868-868.6 MHz with 25 mW ERP for Nepal. It is not an official source and does not match the policy. (checked, weak source) https://eleoscompliance.com/en/type-approval/nepal
- Until an official limit is known, designing for 25 mW ERP or less is a careful choice. (guess)

Ask NTA: What are the power limit, the duty cycle and the allowed antenna gain? Is a LoRa link from a sensor to a relay, or from relay to relay, "backhaul"? If yes, can a government warning system get an exception or another band?

## 3. Permission to run the network

- The IoT framework treats IoT services connected to the internet or to a company network as "outdoor" services. These need an authorisation as a value-added service. (checked) https://nta.gov.np/uploads/contents/Decision%20no%204967%20IOT%20M2M%20Regulatory%20framework.pdf
- Licensed telecom, network and internet companies may build IoT networks in licence-exempt bands without another licence. (checked, same PDF, 5.1 and 6.2)
- For research and development there is a special authorisation. It is for non-commercial use, for a limited time and free of charge. (checked, same PDF, 5.4)
- At least one copy of all relevant data must be stored in Nepal. (checked, same PDF, 9.4)
- The Radio Act 2014 (1957), section 3, forbids keeping, making or using a radio device without a licence. The exception covers licensed telecom operators and their customers. (checked, Nepali text of the Law Commission) https://giwmscdnone.gov.np/media/pdf_upload/1.%E0%A4%B0%E0%A4%A1%E0%A4%AF_%E0%A4%90%E0%A4%A8_%E0%A5%A8%E0%A5%A6%E0%A5%A7%E0%A5%AA.pdf
- For use without a licence the Act provides that the device is taken away and a fine is set according to its value. Other breaches cost up to NPR 50,000. A repeated breach costs double. (checked, section 6, same PDF)
- The Radio Communication (License) Rules 1992 exempt only small items such as toys and receivers, plus devices named in a Gazette notice (Rule 18). Offices and projects of the Government of Nepal pay no licence fee (Rule 11). (checked, private copy of the rules) https://www.nepalarchives.com/?p=2474
- On 13.11.2082 (about 25 February 2026) NTA warned again that unauthorised radio equipment will lead to action under the Radio Act, section 3, and the Telecommunications Act, section 21. The notice is mainly about mobile signal boosters. (checked) https://nta.gov.np/content/-114

Ask NTA and the Ministry of Communication: Does the frequency exemption also remove the need for a Radio Act licence for the device? Would the research authorisation cover a pilot? Can the Department of Hydrology and Meteorology (DHM) or the disaster authority (NDRRMA) be the holder?

## 4. Satellite terminals

- The definition of radio device in the Radio Act names Inmarsat and all kinds of satellite equipment. (checked, section 2, same PDF as above)
- Two companies hold GMPCS licences: Constellation Pvt Ltd (Thuraya) and iFour Technology. (checked, 10 July 2026) https://kathmandupost.com/science-technology/2026/07/10/starlink-eyes-nepal-entry-via-bangladesh-but-domestic-regulatory-policy-hurdles-persist
- iFour (i4 Technologies) gets its service from Inmarsat. (checked, private shop page of October 2026) https://qualitycomputer.com.np/blog/latest-tech-blogs-in-nepal-1/starlink-in-nepal-365
- Viasat IoT Nano runs on the former Inmarsat L-band network, so iFour is the natural first contact. We found no page that says iFour may offer IoT Nano. (guess)
- The policy's satellite table lists 1525-1559 and 1626.5-1660.5 MHz for mobile satellite service (GMPCS). (checked) https://www.nta.gov.np/uploads/contents/Radio-Frequency-Policy-2080-English.pdf
- The Iridium band, 1616-1626.5 MHz, is not in that table. (The table was checked; the Iridium band is from general knowledge, not read on a page today.) So Iridium looks harder to get approved than Inmarsat/Viasat. (guess)
- NTA approves the use of satellite frequencies in coordination with the ministry. (checked, point 7.3.3, same PDF)
- The 1992 rules allow a licence for a satellite system for a person or team in "expedition research and similar types of risky and special act", for a set purpose and time. (checked, Rule 8) https://www.nepalarchives.com/?p=2474
- NTA has warned that unlicensed use of foreign satellite internet breaks section 21 of the Telecommunications Act. (checked) https://www.nepalitelecom.com/nta-warns-of-unauthorized-satellite-internet-operation-in-base-camps
- Running a telecom service without a licence can cost up to NPR 50,000 and the service can be stopped. (checked, section 47, older English copy) https://www.itu.int/ITU-D/treg/Legislation/Nepal/law.htm
- We did not find a rule for a private or foreign person who brings in an Iridium device. We did not find VSAT licence terms or fees for a closed government network.

Ask NTA, Constellation and iFour: May a machine terminal (Iridium SBD, Viasat IoT Nano) be used with a foreign subscription? Must the subscription be bought from a Nepali licence holder? What does a VSAT licence for a government warning network need?

## 5. Starlink

- No licence as of October 2026. Nepal requires at least 20 % Nepali ownership and Starlink wants 100 %. (checked, private page updated 31 October 2026) https://qualitycomputer.com.np/blog/latest-tech-blogs-in-nepal-1/starlink-in-nepal-365
- The Kathmandu Post reported the same on 10 July 2026: NTA said the company must first register and get permission. (checked) https://kathmandupost.com/science-technology/2026/07/10/starlink-eyes-nepal-entry-via-bangladesh-but-domestic-regulatory-policy-hurdles-persist
- We found no report from December 2026. The status today is therefore not confirmed.
- After the flood of 26 August 2026, Ncell used low-orbit satellite links at sites in Nuwakot and said it had NTA approval. (checked, second-hand page) https://icenepal.com/news/nepal-engineering/ncell-leo-satellite-wifi-nuwakot  So a licensed operator can get such approval in an emergency. (guess)

Ask NTA: Has anything changed since October 2026? Can a licensed operator run a low-orbit link for a warning system?

## 6. Import and customs

- Nepal told the WTO that radio equipment under customs codes 8525 and 8527 needs an import licence that is not automatic. The Ministry of Communication and Information Technology is responsible. (checked) https://qr.wto.org/en/qrs/9048
- A recommendation from that ministry is needed for transmitters, receivers and link radio. GSM phones and satellite phones that connect to a licensed GMPCS network are excepted. (checked, Nepal's answers to the WTO; date of the answers not seen) https://lic-public.wto.org/en/product-categories/597/procedure
- According to the same page the licence takes about two working days, costs NPR 5,000 to 10,000 and is valid for six months. (checked, same page; may be old)
- A type approval certificate is not an import licence. (checked) https://www.nta.gov.np/uploads/contents/TAP-04%20(2016).pdf
- We did not find duty rates for batteries, solar parts or radios, nor a rule on duty relief for this kind of project.

Ask the ministry and the Department of Customs: Which customs codes apply to the box? Is it easier to import modules or finished boxes? Is duty waived if DHM or NDRRMA is the importer? What rules apply to lithium batteries?

## 7. SIM cards for machines

- The IoT framework allows data-only SIM cards for machines, with voice switched off. Using them for anything else is forbidden. The provider must keep records. Roaming is allowed. (checked, points 8.3 to 8.6) https://nta.gov.np/uploads/contents/Decision%20no%204967%20IOT%20M2M%20Regulatory%20framework.pdf
- In 2022 NTA allowed Nepal Telecom to give machine SIM cards to DHM. (checked) https://nepalitelecom.com/2022/06/nta-allows-m2m-sim-cards-for-caan-and-dhm.html
- Later NTA allowed Nepal Telecom to sell machine SIM cards in a new number range. (checked) https://www.nepalitelecom.com/ntc-m2m-sim-cards
- SIM cards may only be sold after the customer form (KYC) and the papers have been checked. (checked) https://nta.gov.np/content/urgent-notice-issued-by-nepal-telecommunication-authority-regarding-sale-and-distribution-of-sim-card-rimcard-of-mobile-service
- A national identity card or number is required to buy a new SIM card. (checked, news page, 2025) https://www.nepalitelecom.com/national-identity-card-mandatory-to-buy-a-sim-card-in-nepal  We found no text on how this works for organisations or machines.
- Selling foreign SIM cards in Nepal needs permission from NTA. (search) https://nepalitelecom.com/nta-permission-mandatory-to-sell-foreign-sim-recharge-cards-in-nepal

Ask Nepal Telecom and Ncell: Can DHM or a municipality hold the machine SIM cards? Is a foreign roaming IoT SIM accepted for permanent use? Can one box use both networks?

## 8. Who may warn the public

- We found no law that says only DHM, NDRRMA or the local government may sound a siren. This does not prove that there is none.
- The Disaster Risk Reduction and Management Act 2074 gives early warning tasks to several levels. The Executive Committee ensures a national early warning system (section 8 o). The provinces run their own systems. The Local Disaster Management Committee develops and operates the early warning system at local level (section 17). (checked, English translation) https://dpnet.org.np/uploads/files/DRRM_Act_and_Regulation_english%202022-04-13%2007-11-33.pdf
- NDRRMA runs the National Emergency Operations Centre, which gives early information to all concerned. Security agencies also have the task to give early warning, under the direction of the committees. (checked, sections 11 and 18, same PDF)
- Whoever makes or spreads a false alarm about a disaster that leads to panic can be fined up to NPR 100,000 or jailed for up to six months, or both. (checked, section 24 (2) a, same PDF)
- On 26 August 2026 DHM's Flood Forecasting Division sent 679,295 warning SMS messages at 09:15, 38 minutes after the collapse at 08:37. (checked) https://nset.org.np/wp-content/uploads/2026/09/Situation-Report-19_NDRRMA_20-Sept-2026.pdf
- LIRNEasia writes that the duty of officials to act on a DHM warning "has never been written down". (checked) https://lirneasia.net/2026/10/nepals-bhotekoshi-disaster-every-link-existed-nothing-joined-them/
- The flood destroyed the communication towers in Rasuwa, according to the NDRRMA spokesperson. (checked) https://kathmandupost.com/national/2026/09/02/nepal-sent-its-disaster-alert-38-minutes-after-the-glacier-collapse-it-wasn-t-enough  The box must therefore not depend on the mobile network alone.
- DHM published a standard procedure for flood early warning in 2018. We could not open the document itself. (search) https://www.preventionweb.net/quick/47451

Ask DHM, NDRRMA, the District Administration Office Rasuwa and the municipalities: Who may release a siren? May a siren start automatically without a person? Who answers for a false alarm? Which sound and which words are to be used?

## 9. Work inside Langtang National Park

- The Himalayan National Park Rules 1979 apply to Langtang National Park. (checked) http://faolex.fao.org/docs/pdf/NEP226556_1979.pdf
- Without written permission of the warden nobody may build or possess any structure, clear or occupy land, cut plants, dig, or stay overnight in the park (Rule 7). (checked, same PDF)
- Research or other work in the park needs prior approval from the Government of Nepal. A copy of the research must be handed in (Rule 12). (checked, same PDF)
- Only park staff may put up signs or notices (Rule 13). Travel between 19:00 and 05:00 needs permission, except for local people and government staff on duty (Rule 17). (checked, same PDF)
- FAOLEX lists the rules as not repealed. Later changes are possible. (checked) https://leap.unep.org/en/countries/np/national-legislation/himalayan-national-park-rules-2036-1979
- An old fee list gives NPR 3,000 per entry for foreigners, NPR 1,500 for people from SAARC countries, and free entry for Nepali people. Newer travel sites report NPR 100 for Nepali people. (checked, old list) https://trade.ntb.gov.np/wp-content/uploads/2013/08/Entrance-Fees-to-Protected-Areas.pdf
- We did not find a current form, fee or processing time for research or technical installations, nor whether an environmental study is needed.

Ask the Department of National Parks and Wildlife Conservation and the park office: Which permit covers a mast with a solar panel? Is an environmental study needed? Which sites lie in the park, in the buffer zone or on community land? Are drones allowed for the site survey?

## Suggested order of steps (guess)

1. Find a Nepali holder for the project (DHM, NDRRMA, a municipality or a licensed operator). Most permits need one.
2. Ask NTA for a research authorisation for a pilot and for a written answer on "backhaul".
3. Ask iFour and Constellation about machine terminals.
4. Ask for sample import authorisation, then for type approval.
5. Ask the park and the local government for the sites.
6. Agree in writing who releases an alarm before any siren is connected.
