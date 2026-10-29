# Tickmark taxonomy v2

Experimental product contract, version `tickmark-taxonomy-2.0.0`, 2026-10-27.

15 L1 / 71 L2 / 338 L3. Machine contract: [taxonomy_v2.yaml](taxonomy_v2.yaml).

Each L3 has explicit parents and budget/bookkeeping views. Generic source basic categories
are represented as explicitly broad leaves; they do not supply unavailable detail.
When evidence supports only a parent, return that parent and retain uncertainty.

The public Overture September 2026 category snapshot is the latest taxonomy CSV linked
by the October release documentation. Primary labels map through its official basic-category
crosswalk. Unknown or newly introduced labels remain unmapped. FSQ mappings use exact
labels or a known ancestor; ancestor backoff is reported, not a fine-category claim.

MCCs are compatible examples, not observed assignments or a complete network registry.
Visa and IRS snapshots and hashes are local; Mastercard returned HTTP 403 and its public
web-readable booklet informed the design only. No network-owned manual is redistributed.

Bookkeeping candidates require invoices, client purpose, direction and allocation.
Current expense, inventory, capital property, principal and personal use must be distinguished.
`needs_context` records these specific missing facts. No arithmetic or tax deduction is inferred.
Meals carry a usual 50% T2125 rule flag with exceptions; T776 board and lodging are personal expenses.
Refunds reverse the linked original class; cash and card payments move balance-sheet amounts.
Tax forms and rules need accountant review before production use.

CRA references: [T2125](https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/sole-proprietorships-partnerships/report-business-income-expenses/completing-form-t2125/expenses-section-form-t2125.html),
[T776](https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/rental-income/completing-form-t776-statement-real-estate-rentals/rental-expenses-you-deduct.html).

## Hierarchy

| L1 | L2 | L3 |
|---|---|---|
| arts_and_entertainment | attractions | amusement_attraction |
| arts_and_entertainment | attractions | amusement_park |
| arts_and_entertainment | attractions | animal_attraction |
| arts_and_entertainment | attractions | aquarium |
| arts_and_entertainment | attractions | zoo |
| arts_and_entertainment | attractions | rural_attraction |
| arts_and_entertainment | attractions | rodeo |
| arts_and_entertainment | attractions | science_attraction |
| arts_and_entertainment | attractions | planetarium |
| arts_and_entertainment | visual_arts | arts_and_crafts_space |
| arts_and_entertainment | visual_arts | art_gallery |
| arts_and_entertainment | visual_arts | sculpture_statue |
| arts_and_entertainment | visual_arts | street_art |
| arts_and_entertainment | visual_arts | makerspace |
| arts_and_entertainment | visual_arts | museum |
| arts_and_entertainment | events_and_performance | event_venue |
| arts_and_entertainment | events_and_performance | festival_venue |
| arts_and_entertainment | events_and_performance | fairgrounds |
| arts_and_entertainment | events_and_performance | performing_arts_venue |
| arts_and_entertainment | events_and_performance | comedy_club |
| arts_and_entertainment | events_and_performance | music_venue |
| arts_and_entertainment | events_and_performance | theatre_venue |
| arts_and_entertainment | events_and_performance | stadium_arena |
| arts_and_entertainment | events_and_performance | ticket_office_or_booth |
| arts_and_entertainment | cinema_and_games | gaming_venue |
| arts_and_entertainment | cinema_and_games | arcade |
| arts_and_entertainment | cinema_and_games | casino |
| arts_and_entertainment | cinema_and_games | movie_theater |
| arts_and_entertainment | nightlife_and_clubs | nightlife_venue |
| arts_and_entertainment | nightlife_and_clubs | adult_entertainment_venue |
| arts_and_entertainment | nightlife_and_clubs | dance_club |
| arts_and_entertainment | nightlife_and_clubs | social_club |
| arts_and_entertainment | nightlife_and_clubs | country_club |
| arts_and_entertainment | entertainment_other | arts_and_entertainment |
| arts_and_entertainment | entertainment_other | spiritual_advising |
| arts_and_entertainment | entertainment_other | astrological_advising |
| arts_and_entertainment | entertainment_other | psychic_advising |
| community_and_government | civic_and_community | community_and_government |
| community_and_government | civic_and_community | civic_organization |
| community_and_government | civic_and_community | civic_center |
| community_and_government | civic_and_community | labor_union |
| community_and_government | civic_and_community | political_organization |
| community_and_government | civic_and_community | social_or_community_service |
| community_and_government | civic_and_community | community_center |
| community_and_government | civic_and_community | food_bank |
| community_and_government | civic_and_community | youth_organization |
| community_and_government | government_and_defense | government_office |
| community_and_government | government_and_defense | courthouse |
| community_and_government | government_and_defense | embassy |
| community_and_government | government_and_defense | government_department |
| community_and_government | government_and_defense | military_site |
| community_and_government | government_and_defense | military_base |
| community_and_government | government_and_defense | military_office |
| community_and_government | public_facilities | public_facility |
| community_and_government | public_facilities | public_fountain |
| community_and_government | public_facilities | public_pathway |
| community_and_government | public_facilities | public_plaza |
| community_and_government | public_facilities | public_restroom |
| community_and_government | public_safety | public_safety_service |
| community_and_government | public_safety | fire_station |
| community_and_government | public_safety | jail_or_prison |
| community_and_government | public_safety | police_station |
| community_and_government | utilities | public_utility |
| community_and_government | utilities | electric_utility_provider |
| community_and_government | utilities | natural_gas_utility_provider |
| community_and_government | utilities | water_utility_provider |
| cultural_and_historic | heritage | cultural_and_historic |
| cultural_and_historic | heritage | cultural_center |
| cultural_and_historic | heritage | historic_site |
| cultural_and_historic | heritage | castle |
| cultural_and_historic | heritage | fort |
| cultural_and_historic | heritage | lighthouse |
| cultural_and_historic | heritage | memorial_site |
| cultural_and_historic | heritage | cemetery |
| cultural_and_historic | heritage | monument |
| cultural_and_historic | religion | place_of_worship |
| cultural_and_historic | religion | buddhist_place_of_worship |
| cultural_and_historic | religion | christian_place_of_worship |
| cultural_and_historic | religion | hindu_place_of_worship |
| cultural_and_historic | religion | jewish_place_of_worship |
| cultural_and_historic | religion | muslim_place_of_worship |
| cultural_and_historic | religion | religious_landmark |
| cultural_and_historic | religion | religious_organization |
| cultural_and_historic | religion | religious_retreat_or_center |
| education | schools | place_of_learning |
| education | schools | academy |
| education | schools | elementary_school |
| education | schools | high_school |
| education | schools | kindergarten |
| education | schools | middle_school |
| education | schools | preschool |
| education | schools | specialty_school |
| education | higher_education | college_university |
| education | higher_education | campus |
| education | higher_education | campus_building |
| education | learning_and_research | education |
| education | learning_and_research | education_office |
| education | learning_and_research | school_district_office |
| education | learning_and_research | educational_facility |
| education | learning_and_research | educational_service |
| education | learning_and_research | tutoring_service |
| education | learning_and_research | library |
| education | learning_and_research | class_venue |
| education | learning_and_research | research_institute |
| food_and_drink | restaurants | food_and_drink |
| food_and_drink | restaurants | restaurant |
| food_and_drink | restaurants | casual_eatery |
| food_and_drink | restaurants | fast_food_restaurant |
| food_and_drink | restaurants | food_court |
| food_and_drink | restaurants | food_truck_stand |
| food_and_drink | coffee_and_beverages | cafe |
| food_and_drink | coffee_and_beverages | non_alcoholic_beverage_venue |
| food_and_drink | coffee_and_beverages | coffee_shop |
| food_and_drink | coffee_and_beverages | smoothie_juice_bar |
| food_and_drink | bars_and_producers | alcoholic_beverage_venue |
| food_and_drink | bars_and_producers | bar |
| food_and_drink | bars_and_producers | brewery |
| food_and_drink | bars_and_producers | distillery |
| food_and_drink | bars_and_producers | lounge |
| food_and_drink | bars_and_producers | winery |
| geographic_entities | built_destinations | geographic_entities |
| geographic_entities | built_destinations | built_feature |
| geographic_entities | built_destinations | bridge |
| geographic_entities | built_destinations | building |
| geographic_entities | built_destinations | dam |
| geographic_entities | built_destinations | dock |
| geographic_entities | built_destinations | garden |
| geographic_entities | built_destinations | marina |
| geographic_entities | built_destinations | pier |
| geographic_entities | land_destinations | land_feature |
| geographic_entities | land_destinations | beach |
| geographic_entities | land_destinations | canyon |
| geographic_entities | land_destinations | forest |
| geographic_entities | land_destinations | hill |
| geographic_entities | land_destinations | island |
| geographic_entities | land_destinations | mountain |
| geographic_entities | land_destinations | nature_reserve |
| geographic_entities | land_destinations | valley |
| geographic_entities | land_destinations | scenic_viewpoint |
| geographic_entities | water_destinations | water_feature |
| geographic_entities | water_destinations | canal |
| geographic_entities | water_destinations | hot_springs |
| geographic_entities | water_destinations | lake |
| geographic_entities | water_destinations | ocean |
| geographic_entities | water_destinations | river |
| geographic_entities | water_destinations | sea |
| geographic_entities | water_destinations | waterfall |
| health_care | hospitals_and_emergency | health_care |
| health_care | hospitals_and_emergency | emergency_or_urgent_care_facility |
| health_care | hospitals_and_emergency | emergency_department |
| health_care | hospitals_and_emergency | urgent_care_clinic |
| health_care | hospitals_and_emergency | walk_in_clinic |
| health_care | hospitals_and_emergency | hospital |
| health_care | hospitals_and_emergency | general_hospital |
| health_care | hospitals_and_emergency | specialty_hospital |
| health_care | primary_and_specialist | medical_service |
| health_care | primary_and_specialist | outpatient_care_facility |
| health_care | primary_and_specialist | pediatric_clinic |
| health_care | primary_and_specialist | primary_care_or_general_clinic |
| health_care | primary_and_specialist | reproductive_perinatal_and_womens_care |
| health_care | primary_and_specialist | specialized_health_care |
| health_care | primary_and_specialist | specialized_medical_facility |
| health_care | primary_and_specialist | surgery |
| health_care | dental_and_vision | dental_clinic |
| health_care | dental_and_vision | vision_or_eye_care_clinic |
| health_care | mental_health_and_rehab | behavioral_or_mental_health_clinic |
| health_care | mental_health_and_rehab | complementary_and_alternative_medicine |
| health_care | mental_health_and_rehab | physical_medicine_and_rehabilitation |
| health_care | diagnostics | diagnostics_imaging_or_lab_service |
| lifestyle_services | pets | animal_or_pet_service |
| lifestyle_services | personal_care | lifestyle_services |
| lifestyle_services | personal_care | personal_or_beauty_service |
| lifestyle_services | personal_care | wellness_service |
| lifestyle_services | catering | food_service |
| lodging | hotels | lodging |
| lodging | hotels | hotel |
| lodging | hotels | inn |
| lodging | hotels | resort |
| lodging | hotels | bed_and_breakfast |
| lodging | camping | campground |
| lodging | camping | rv_park |
| lodging | private_accommodation | private_lodging |
| services_and_business | agriculture_and_industry | agricultural_service |
| services_and_business | agriculture_and_industry | farm |
| services_and_business | agriculture_and_industry | b2b_energy_and_utility_service |
| services_and_business | agriculture_and_industry | b2b_industrial_and_machine_service |
| services_and_business | agriculture_and_industry | manufacturer |
| services_and_business | agriculture_and_industry | supplier_or_distributor |
| services_and_business | agriculture_and_industry | wholesaler |
| services_and_business | agriculture_and_industry | industrial_facility_or_service |
| services_and_business | agriculture_and_industry | utility_energy_infrastructure |
| services_and_business | business_professional | services_and_business |
| services_and_business | business_professional | b2b_service |
| services_and_business | business_professional | b2b_office_and_professional_service |
| services_and_business | business_professional | corporate_or_business_office |
| services_and_business | business_professional | design_service |
| services_and_business | business_professional | professional_service |
| services_and_business | technology_and_science | b2b_science_and_technology_service |
| services_and_business | technology_and_science | technical_service |
| services_and_business | technology_and_science | environmental_or_ecological_service |
| services_and_business | construction_and_home | building_or_construction_service |
| services_and_business | construction_and_home | home_service |
| services_and_business | property | housing_or_property_service |
| services_and_business | property | apartment |
| services_and_business | property | condominium |
| services_and_business | property | senior_living_facility |
| services_and_business | property | real_estate_service |
| services_and_business | finance | financial_service |
| services_and_business | finance | atm |
| services_and_business | finance | bank_or_credit_union |
| services_and_business | legal | legal_service |
| services_and_business | legal | attorney_or_law_firm |
| services_and_business | logistics_and_rental | b2b_transportation_and_storage_service |
| services_and_business | logistics_and_rental | rental_service |
| services_and_business | logistics_and_rental | shipping_or_delivery_service |
| services_and_business | logistics_and_rental | storage_facility |
| services_and_business | media_and_print | media_service |
| services_and_business | media_and_print | radio_station |
| services_and_business | media_and_print | television_station |
| services_and_business | media_and_print | printing_service |
| services_and_business | household_and_events | event_or_party_service |
| services_and_business | household_and_events | family_service |
| services_and_business | household_and_events | laundry_service |
| services_and_business | household_and_events | security_service |
| services_and_business | communications | telecommunications_service |
| shopping | general_retail | shopping |
| shopping | general_retail | convenience_store |
| shopping | general_retail | department_store |
| shopping | general_retail | discount_store |
| shopping | general_retail | kiosk |
| shopping | general_retail | second_hand_store |
| shopping | general_retail | shopping_mall |
| shopping | general_retail | shopping_service |
| shopping | general_retail | specialty_store |
| shopping | general_retail | superstore |
| shopping | general_retail | warehouse_club_store |
| shopping | food_retail | food_and_beverage_store |
| shopping | food_retail | market |
| shopping | food_retail | farmers_market |
| shopping | clothing_and_beauty | fashion_and_apparel_store |
| shopping | clothing_and_beauty | personal_care_and_beauty_store |
| shopping | home_and_office | hardware_home_and_garden_store |
| shopping | home_and_office | office_supply_store |
| shopping | electronics_and_media | electronics_store |
| shopping | electronics_and_media | books_music_and_video_store |
| shopping | hobbies_and_gifts | animal_and_pet_store |
| shopping | hobbies_and_gifts | arts_crafts_and_hobby_store |
| shopping | hobbies_and_gifts | flowers_and_gifts_store |
| shopping | hobbies_and_gifts | musical_instrument_and_pro_audio_store |
| shopping | hobbies_and_gifts | sporting_goods_store |
| shopping | hobbies_and_gifts | toys_and_games_store |
| shopping | pharmacies | pharmacy_and_drug_store |
| shopping | vehicles | vehicle_parts_store |
| shopping | vehicles | vehicle_dealer |
| shopping | vehicles | auto_dealer |
| sports_and_recreation | parks_and_trails | sports_and_recreation |
| sports_and_recreation | parks_and_trails | park |
| sports_and_recreation | parks_and_trails | dog_park |
| sports_and_recreation | parks_and_trails | national_park |
| sports_and_recreation | parks_and_trails | playground |
| sports_and_recreation | parks_and_trails | recreational_trail_or_path |
| sports_and_recreation | fitness | sport_or_fitness_facility |
| sports_and_recreation | fitness | fitness_studio |
| sports_and_recreation | fitness | gym |
| sports_and_recreation | sport_facilities | golf_course |
| sports_and_recreation | sport_facilities | skate_park |
| sports_and_recreation | sport_facilities | skating_rink |
| sports_and_recreation | sport_facilities | sport_court |
| sports_and_recreation | sport_facilities | sport_field |
| sports_and_recreation | sport_facilities | sports_complex |
| sports_and_recreation | sport_facilities | swimming_pool |
| sports_and_recreation | sport_organizations | recreational_equipment_rental |
| sports_and_recreation | sport_organizations | sport_league |
| sports_and_recreation | sport_organizations | sport_or_recreation_club |
| sports_and_recreation | sport_organizations | sport_team |
| travel_and_transportation | air_and_travel | travel_and_transportation |
| travel_and_transportation | air_and_travel | air_transport_facility_or_service |
| travel_and_transportation | air_and_travel | airport |
| travel_and_transportation | air_and_travel | travel_service |
| travel_and_transportation | fuel_and_charging | fueling_station |
| travel_and_transportation | fuel_and_charging | ev_charging_station |
| travel_and_transportation | fuel_and_charging | gas_station |
| travel_and_transportation | ground_transport | ground_transport_facility_or_service |
| travel_and_transportation | ground_transport | public_transit_facility_or_service |
| travel_and_transportation | ground_transport | rail_facility_or_service |
| travel_and_transportation | ground_transport | train_station |
| travel_and_transportation | ground_transport | rest_stop |
| travel_and_transportation | ground_transport | toll_station |
| travel_and_transportation | ground_transport | taxi_or_ride_share_service |
| travel_and_transportation | parking | parking |
| travel_and_transportation | parking | park_and_ride |
| travel_and_transportation | parking | parking_garage |
| travel_and_transportation | parking | parking_lot |
| travel_and_transportation | vehicle_maintenance | vehicle_service |
| travel_and_transportation | vehicle_maintenance | automotive_service |
| travel_and_transportation | water_transport | water_transport_facility_or_service |
| travel_and_transportation | water_transport | ferry_service |
| travel_and_transportation | water_transport | water_taxi_service |
| financial_transactions | transfers | internal_transfer |
| financial_transactions | transfers | interbank_transfer |
| financial_transactions | transfers | person_to_person_transfer |
| financial_transactions | transfers | international_remittance |
| financial_transactions | transfers | investment_transfer |
| financial_transactions | debt_payments | card_payment |
| financial_transactions | debt_payments | loan_principal |
| financial_transactions | debt_payments | mortgage_principal |
| financial_transactions | fees | bank_fee |
| financial_transactions | fees | overdraft_fee |
| financial_transactions | fees | card_annual_fee |
| financial_transactions | fees | foreign_exchange_fee |
| financial_transactions | fees | processor_fee |
| financial_transactions | interest | interest_income |
| financial_transactions | interest | loan_interest |
| financial_transactions | interest | mortgage_interest |
| financial_transactions | interest | card_interest |
| financial_transactions | income_and_payroll | payroll_income |
| financial_transactions | income_and_payroll | business_receipt |
| financial_transactions | income_and_payroll | employee_payroll |
| financial_transactions | income_and_payroll | pension_income |
| financial_transactions | income_and_payroll | benefit_income |
| financial_transactions | reversals_and_cash | merchant_refund |
| financial_transactions | reversals_and_cash | chargeback |
| financial_transactions | reversals_and_cash | cash_withdrawal |
| financial_transactions | reversals_and_cash | cash_deposit |
| financial_transactions | government_payments | income_tax |
| financial_transactions | government_payments | sales_tax_remittance |
| financial_transactions | government_payments | payroll_tax_remittance |
| financial_transactions | government_payments | property_tax |
| financial_transactions | government_payments | government_fee |
| financial_transactions | government_payments | tax_refund |
| financial_transactions | gifts_and_donations | personal_gift |
| financial_transactions | gifts_and_donations | charitable_donation |
| financial_transactions | gifts_and_donations | political_contribution |
| digital_services | software_and_media | software_subscription |
| digital_services | software_and_media | cloud_hosting |
| digital_services | software_and_media | streaming_subscription |
| digital_services | software_and_media | digital_content |
| services_and_business | finance | insurance |

## Budget view

These rollups differ from the merchant/place hierarchy. Money movements do not count as consumption;
reversals link to the original transaction, and physical destinations alone are reference categories.

| Budget category | L3 count |
|---|---|
| business.industry | 9 |
| business.legal | 2 |
| business.media_and_print | 4 |
| business.payroll | 1 |
| business.professional_services | 6 |
| business.shipping_and_rental | 4 |
| business.technology | 3 |
| community.culture_and_religion | 17 |
| community.government_and_civic | 21 |
| education.learning | 20 |
| finance.fees | 5 |
| finance.interest_expense | 3 |
| finance.provider_unknown_transaction | 3 |
| food.alcohol_and_bars | 6 |
| food.catering | 1 |
| food.coffee | 4 |
| food.dining | 6 |
| food.groceries | 3 |
| giving.charitable_donation | 1 |
| giving.personal_gift | 1 |
| giving.political_contribution | 1 |
| health.medical | 22 |
| health.pharmacy | 1 |
| home.property_services | 5 |
| home.repairs_and_services | 2 |
| home.telecom | 1 |
| home.utilities | 4 |
| income.benefit_income | 1 |
| income.business_receipt | 1 |
| income.interest | 1 |
| income.payroll_income | 1 |
| income.pension_income | 1 |
| insurance | 1 |
| leisure.entertainment | 35 |
| leisure.fitness_and_recreation | 20 |
| movement.card_payment | 1 |
| movement.cash | 2 |
| movement.debt_principal | 2 |
| movement.transfer | 5 |
| personal.care | 3 |
| personal.household_and_events | 4 |
| personal.pets | 1 |
| reference.destination_only | 34 |
| reversal.link_original | 3 |
| shopping.clothing_and_beauty | 2 |
| shopping.electronics_and_media | 2 |
| shopping.general | 11 |
| shopping.hobbies_and_gifts | 6 |
| shopping.home_and_office | 2 |
| subscriptions.media | 2 |
| subscriptions.software | 2 |
| taxes.government_fee | 1 |
| taxes.income_tax | 1 |
| taxes.payroll_tax_remittance | 1 |
| taxes.property_tax | 1 |
| taxes.sales_tax_remittance | 1 |
| transport.fuel | 3 |
| transport.maintenance | 2 |
| transport.parking | 4 |
| transport.transit_and_taxi | 7 |
| transport.vehicle_purchase_and_parts | 3 |
| transport.water | 3 |
| travel.lodging | 8 |
| travel.transport | 4 |

## v3.1 crosswalk

Every coarse merchant category splits into finer leaves; source evidence selects the leaf.
Multiple v3.1 classes can share new parents (e.g. retail and groceries both under shopping).
This is a parent merge, not a forced leaf merge. `other` cannot be converted without evidence.

| v3.1 | Relation | Candidate count |
|---|---|---|
| dining_coffee | split_requires_evidence | 16 |
| groceries | split_requires_evidence | 3 |
| shopping_retail | split_requires_evidence | 30 |
| fuel | split_requires_evidence | 3 |
| transportation | split_requires_evidence | 16 |
| travel | split_requires_evidence | 12 |
| entertainment | split_requires_evidence | 57 |
| health_pharmacy | split_requires_evidence | 23 |
| personal_care | split_requires_evidence | 5 |
| gifts_donations | split_requires_evidence | 9 |
| utilities_telecom | split_requires_evidence | 5 |
| subscriptions_software | split_requires_evidence | 4 |
| insurance | direct | 1 |
| income | split_requires_evidence | 6 |
| internal_transfer | split_requires_evidence | 5 |
| credit_card_payment | direct | 1 |
| cash_atm | split_requires_evidence | 2 |
| government_taxes | split_requires_evidence | 6 |
| fees_interest | split_requires_evidence | 9 |
| housing | split_requires_evidence | 7 |
| education | split_requires_evidence | 20 |
| professional_services | split_requires_evidence | 11 |
| other | unresolved_requires_evidence | 0 |
