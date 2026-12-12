"""
Training data for the question splitter.

The splitter reads one question and marks the innermost nested phrase, the part that has to be looked up first:

    Who runs the company that makes the Model 3?      ->  "the company that makes the Model 3"
    Who runs Tesla?                                   ->  nothing (one step, ask it as it is)

Recall then looks that phrase up, puts the answer in its place, and asks the splitter again, until nothing is marked.
So the label is a span of the question, or no span. The model never writes text.

    python training/splitter/generate.py OUT_DIR [N_TRAIN]

Writes OUT_DIR/train.jsonl, val_seen.jsonl (same wordings, other names) and val_unseen.jsonl (relations and names the
training file never shows). Each line: {"q", "start", "end", "span", "who", "depth", "kind"}; start = end = -1 when there
is no span; who = 1 when the phrase stands for a person. Everything is made up here (no benchmark question, no LLM); names are a mix of real-looking and invented
ones, and many contain "of", "the", "who", "where" or "'s" so that a name is never mistaken for a nested phrase.
"""
import json
import pathlib
import random
import sys

REL = {}      # (subject type, relation) -> {"o": object type, "np": [...], "q": [...]}


def R(st, rel, ot, np, q):
    REL[(st, rel)] = {"o": ot, "np": np, "q": q}


# ---- people -------------------------------------------------------------------------------------------------------
R("person", "birthplace", "city",
  ["the birthplace of {x}", "{x}'s birthplace", "the city where {x} was born", "the city {x} was born in",
   "the place {x} was born", "{x}'s hometown", "the town {x} comes from", "the city in which {x} was born",
   "the place of birth of {x}"],
  ["Where was {x} born?", "In which city was {x} born?", "Which city is {x} from?", "Where is {x} from?",
   "What city was {x} born in?", "Where did {x} grow up?"])
R("person", "residence", "city",
  ["the city where {x} lives", "{x}'s home city", "the city {x} lives in", "the place {x} calls home",
   "the city {x} moved to", "the town where {x} is living", "the city that {x} lives in"],
  ["Where does {x} live?", "Which city does {x} live in?", "Where is {x} living now?", "In what city does {x} live?",
   "Where did {x} move to?"])
R("person", "employer", "company",
  ["the company {x} works for", "{x}'s employer", "the company where {x} works", "the firm that employs {x}",
   "the place {x} works at", "the company that hired {x}", "the employer of {x}", "the company {x} joined",
   "{x}'s company", "the organisation {x} works at"],
  ["Where does {x} work?", "Who does {x} work for?", "Which company employs {x}?", "Who is {x}'s employer?",
   "What company does {x} work at?", "Which firm did {x} join?"])
R("person", "spouse", "person",
  ["{x}'s wife", "{x}'s husband", "the spouse of {x}", "the person {x} is married to", "{x}'s partner",
   "the person who married {x}", "the wife of {x}", "the husband of {x}", "the person {x} married"],
  ["Who is {x} married to?", "Who is {x}'s spouse?", "Who did {x} marry?", "Who is the wife of {x}?",
   "Who is {x}'s husband?"])
R("person", "manager", "person",
  ["{x}'s manager", "the manager of {x}", "{x}'s boss", "the person {x} reports to", "whoever manages {x}",
   "the person who manages {x}", "{x}'s line manager", "the boss of {x}"],
  ["Who manages {x}?", "Who does {x} report to?", "Who is {x}'s boss?", "Who is the manager of {x}?",
   "Who is {x}'s manager?"])
R("person", "alma_mater", "university",
  ["{x}'s alma mater", "the university {x} attended", "the university where {x} studied",
   "the school {x} graduated from", "the college {x} went to", "the alma mater of {x}",
   "the university that {x} graduated from", "the institution where {x} was educated"],
  ["Where did {x} study?", "Which university did {x} attend?", "Where did {x} go to college?",
   "What university did {x} graduate from?", "Where was {x} educated?"])
R("person", "sibling", "person",
  ["{x}'s sister", "{x}'s brother", "the sister of {x}", "the brother of {x}", "{x}'s older brother",
   "{x}'s twin sister"],
  ["Who is {x}'s sister?", "Who is the brother of {x}?", "Who is {x}'s brother?", "What is {x}'s sister called?"])
R("person", "doctor", "person",
  ["{x}'s doctor", "the dentist {x} sees", "{x}'s dentist", "the doctor who treats {x}", "the physician of {x}",
   "{x}'s therapist"],
  ["Who is {x}'s doctor?", "Which dentist does {x} see?", "Who treats {x}?", "Who is the dentist of {x}?"])
R("person", "pet", "pet",
  ["{x}'s dog", "{x}'s cat", "the dog {x} adopted", "the pet {x} owns", "the cat that belongs to {x}",
   "the dog of {x}"],
  ["Which pet does {x} own?", "What dog did {x} adopt?", "What is {x}'s dog called?", "Which cat belongs to {x}?"])
R("person", "citizenship", "country",
  ["the country {x} is a citizen of", "{x}'s home country", "the country where {x} holds citizenship",
   "the country {x} comes from", "the country of citizenship of {x}", "{x}'s country"],
  ["Which country is {x} a citizen of?", "What country is {x} from?", "Where does {x} hold citizenship?",
   "Of which country is {x} a citizen?"])
R("person", "car", "product",
  ["the car {x} drives", "{x}'s car", "the car that {x} bought", "the vehicle {x} owns", "the car of {x}"],
  ["What car does {x} drive?", "Which car does {x} own?", "What does {x} drive?", "Which car did {x} buy?"])
R("person", "mentor", "person",
  ["{x}'s mentor", "the mentor of {x}", "the person who mentored {x}", "the coach {x} trains with",
   "{x}'s thesis advisor", "the professor who supervised {x}"],
  ["Who mentored {x}?", "Who is {x}'s mentor?", "Who supervised {x}?", "Who was the thesis advisor of {x}?"])
R("person", "birth_year", "lit",
  ["the year {x} was born", "{x}'s year of birth", "the birth year of {x}", "the year of birth of {x}",
   "{x}'s birthday", "the date {x} was born on"],
  ["When was {x} born?", "What year was {x} born in?", "In what year was {x} born?", "When is {x}'s birthday?"])
R("person", "food", "lit",
  ["{x}'s favourite food", "the food {x} likes most", "the favourite dish of {x}", "{x}'s favorite restaurant",
   "the thing {x} is allergic to"],
  ["What is {x}'s favourite food?", "What does {x} like to eat?", "What is {x} allergic to?",
   "Which restaurant does {x} like best?"])
R("person", "job", "lit",
  ["{x}'s job title", "the role {x} holds", "the profession of {x}", "{x}'s occupation", "the job {x} does"],
  ["What does {x} do for a living?", "What is {x}'s job title?", "What role does {x} hold?",
   "What is the occupation of {x}?"])

# ---- companies ----------------------------------------------------------------------------------------------------
R("company", "ceo", "person",
  ["the CEO of {x}", "{x}'s CEO", "the person who runs {x}", "the chief executive of {x}", "whoever leads {x}",
   "the head of {x}", "{x}'s chief executive", "the person in charge of {x}", "the boss of {x}",
   "the person that leads {x}"],
  ["Who is the CEO of {x}?", "Who runs {x}?", "Who leads {x}?", "Who is {x}'s CEO?", "Who is in charge of {x}?",
   "Who heads {x}?", "By whom is {x} led?"])
R("company", "founder", "person",
  ["the founder of {x}", "{x}'s founder", "the person who founded {x}", "the person who started {x}",
   "whoever set up {x}", "the creator of {x}", "the person that founded {x}"],
  ["Who founded {x}?", "Who is the founder of {x}?", "By whom was {x} founded?", "Who started {x}?",
   "Who set up {x}?", "Who is {x}'s founder?"])
R("company", "hq", "city",
  ["the city where {x} is headquartered", "{x}'s headquarters", "the city {x} is based in",
   "the home city of {x}", "the city in which {x} has its head office", "the location of {x}'s head office",
   "the city that {x} is based in", "the headquarters of {x}"],
  ["Where is {x} headquartered?", "In which city is {x} based?", "Where is {x} based?",
   "Which city is {x} headquartered in?", "Where is the head office of {x}?"])
R("company", "parent", "company",
  ["the parent company of {x}", "{x}'s parent company", "the company that owns {x}", "the owner of {x}",
   "the group {x} belongs to", "the firm that acquired {x}", "the company which bought {x}", "{x}'s owner"],
  ["Who owns {x}?", "Which company owns {x}?", "What is the parent company of {x}?", "Who acquired {x}?",
   "Which group does {x} belong to?", "Who bought {x}?"])
R("company", "investor", "company",
  ["the lead investor in {x}", "the fund that backs {x}", "{x}'s biggest investor", "the firm that invested in {x}",
   "the main backer of {x}", "{x}'s lead investor"],
  ["Who invested in {x}?", "Which fund backs {x}?", "Who is the lead investor in {x}?", "Who is backing {x}?"])
R("company", "flagship", "product",
  ["the flagship product of {x}", "{x}'s main product", "the product {x} is known for",
   "the best-selling product of {x}", "{x}'s flagship product", "the product that {x} makes"],
  ["What is the flagship product of {x}?", "What does {x} make?", "What is {x} known for?",
   "Which product does {x} sell most?"])
R("company", "country", "country",
  ["the country where {x} is headquartered", "the country {x} is based in", "{x}'s home country",
   "the country in which {x} is registered", "the home country of {x}"],
  ["In which country is {x} based?", "Which country is {x} registered in?", "Where is {x} registered?",
   "What country is {x} headquartered in?"])
R("company", "founded", "lit",
  ["the founding year of {x}", "the year {x} was founded", "the year in which {x} was established",
   "{x}'s founding year", "the number of people {x} employs", "{x}'s headcount"],
  ["When was {x} founded?", "In what year was {x} founded?", "What year was {x} established in?",
   "How many people does {x} employ?", "How big is {x}?"])

# ---- places -------------------------------------------------------------------------------------------------------
R("city", "country", "country",
  ["the country {x} is in", "the country where {x} is located", "{x}'s country", "the country that {x} lies in",
   "the country {x} belongs to", "the country of {x}", "the country in which {x} is situated"],
  ["Which country is {x} in?", "In which country is {x}?", "What country is {x} located in?",
   "Where is {x} located?", "Which country does {x} belong to?"])
R("city", "mayor", "person",
  ["the mayor of {x}", "{x}'s mayor", "the person who serves as mayor of {x}", "whoever governs {x}",
   "the person who runs {x}", "the mayor that {x} elected"],
  ["Who is the mayor of {x}?", "Who is {x}'s mayor?", "Who governs {x}?", "Who serves as mayor of {x}?",
   "Who did {x} elect as mayor?"])
R("city", "population", "lit",
  ["the population of {x}", "{x}'s population", "the number of people living in {x}", "the main airport of {x}",
   "{x}'s time zone", "the river that runs through {x}"],
  ["What is the population of {x}?", "How many people live in {x}?", "Which airport serves {x}?",
   "What time zone is {x} in?", "Which river runs through {x}?"])
R("country", "capital", "city",
  ["the capital of {x}", "{x}'s capital", "the capital city of {x}", "the city that serves as capital of {x}",
   "the seat of government of {x}", "{x}'s capital city"],
  ["What is the capital of {x}?", "Which city is the capital of {x}?", "What is {x}'s capital?",
   "Where is the seat of government of {x}?"])
R("country", "head", "person",
  ["the president of {x}", "{x}'s president", "the head of state of {x}", "the prime minister of {x}",
   "the person who leads {x}", "{x}'s head of government", "the leader of {x}", "whoever governs {x}"],
  ["Who is the president of {x}?", "Who is the head of state of {x}?", "Who leads {x}?",
   "Who is {x}'s prime minister?", "Who governs {x}?"])
R("country", "currency", "lit",
  ["the currency of {x}", "{x}'s currency", "the currency used in {x}", "the official language of {x}",
   "{x}'s official language", "the language spoken in {x}", "the national sport of {x}",
   "the population of {x}", "the dialling code of {x}"],
  ["What is the currency of {x}?", "Which currency is used in {x}?", "What language is spoken in {x}?",
   "What is the official language of {x}?", "What is {x}'s national sport?", "How many people live in {x}?"])

# ---- things -------------------------------------------------------------------------------------------------------
R("product", "maker", "company",
  ["the company that makes {x}", "the maker of {x}", "{x}'s manufacturer", "the company behind {x}",
   "the firm that developed {x}", "the manufacturer of {x}", "the company which produces {x}",
   "the developer of {x}", "whoever makes {x}", "the company that built {x}"],
  ["Who makes {x}?", "Which company makes {x}?", "Who developed {x}?", "Who is the manufacturer of {x}?",
   "Which firm produces {x}?", "Who is behind {x}?", "Who built {x}?"])
R("product", "designer", "person",
  ["the designer of {x}", "{x}'s designer", "the person who designed {x}", "the inventor of {x}",
   "the engineer who created {x}", "{x}'s inventor"],
  ["Who designed {x}?", "Who is the designer of {x}?", "Who invented {x}?", "By whom was {x} designed?"])
R("product", "release", "lit",
  ["the release year of {x}", "the year {x} was released", "the price of {x}", "{x}'s price",
   "the year in which {x} came out", "{x}'s launch date"],
  ["When was {x} released?", "How much does {x} cost?", "What year did {x} come out?", "What is the price of {x}?",
   "When did {x} launch?"])
R("book", "author", "person",
  ["the author of {x}", "{x}'s author", "the person who wrote {x}", "the writer of {x}",
   "the novelist who wrote {x}", "whoever wrote {x}"],
  ["Who wrote {x}?", "Who is the author of {x}?", "By whom was {x} written?", "Who is {x}'s author?"])
R("book", "publisher", "company",
  ["the publisher of {x}", "{x}'s publisher", "the company that published {x}", "the house which published {x}",
   "the firm that printed {x}"],
  ["Who published {x}?", "Which company published {x}?", "Who is the publisher of {x}?",
   "By whom was {x} published?"])
R("book", "year", "lit",
  ["the year {x} was published", "the publication year of {x}", "the genre of {x}", "{x}'s page count",
   "the language {x} was written in"],
  ["When was {x} published?", "What genre is {x}?", "How long is {x}?", "In which language was {x} written?"])
R("film", "director", "person",
  ["the director of {x}", "{x}'s director", "the person who directed {x}", "the filmmaker behind {x}",
   "whoever directed {x}", "the director that made {x}"],
  ["Who directed {x}?", "Who is the director of {x}?", "By whom was {x} directed?", "Who made {x}?"])
R("film", "studio", "company",
  ["the studio that produced {x}", "the studio behind {x}", "{x}'s production company",
   "the company that distributed {x}", "the production company of {x}", "the studio which made {x}"],
  ["Which studio produced {x}?", "Who produced {x}?", "Which company distributed {x}?",
   "What studio is behind {x}?"])
R("film", "star", "person",
  ["the lead actor of {x}", "the star of {x}", "{x}'s lead actress", "the actor who stars in {x}",
   "the person who plays the lead in {x}", "the composer of {x}"],
  ["Who stars in {x}?", "Who plays the lead in {x}?", "Who is the star of {x}?", "Who composed the music for {x}?"])
R("band", "singer", "person",
  ["the lead singer of {x}", "{x}'s lead singer", "the frontman of {x}", "the person who fronts {x}",
   "the vocalist of {x}", "{x}'s drummer", "the guitarist of {x}"],
  ["Who is the lead singer of {x}?", "Who fronts {x}?", "Who sings for {x}?", "Who is {x}'s drummer?",
   "Who plays guitar in {x}?"])
R("band", "hometown", "city",
  ["the hometown of {x}", "{x}'s hometown", "the city where {x} was formed", "the city {x} comes from",
   "the place {x} started out in"],
  ["Where was {x} formed?", "Where is {x} from?", "In which city did {x} form?", "Which city does {x} come from?"])
R("band", "label", "company",
  ["the record label of {x}", "{x}'s label", "the label that signed {x}", "the label {x} is signed to",
   "the company which releases {x}'s records"],
  ["Which label signed {x}?", "What label is {x} signed to?", "Who releases the records of {x}?",
   "Who is {x}'s label?"])

# ---- sport and buildings ------------------------------------------------------------------------------------------
R("team", "coach", "person",
  ["the coach of {x}", "{x}'s coach", "the manager of {x}", "the person who coaches {x}", "{x}'s head coach",
   "the captain of {x}", "{x}'s captain", "the person that manages {x}"],
  ["Who coaches {x}?", "Who is the coach of {x}?", "Who manages {x}?", "Who is {x}'s captain?",
   "Who is the head coach of {x}?"])
R("team", "stadium", "building",
  ["the home ground of {x}", "{x}'s stadium", "the stadium where {x} plays", "the venue {x} plays at",
   "the arena that {x} calls home", "{x}'s home ground", "the ground at which {x} plays its home games"],
  ["Where does {x} play?", "What is the home ground of {x}?", "Which stadium does {x} play at?",
   "In which arena does {x} play its home games?"])
R("team", "league", "league",
  ["the league {x} plays in", "{x}'s league", "the league in which {x} competes", "the competition {x} plays in",
   "the league that {x} belongs to", "the league of {x}"],
  ["Which league does {x} play in?", "In which league does {x} compete?", "What league is {x} in?",
   "Which competition does {x} play in?"])
R("team", "city", "city",
  ["the home city of {x}", "{x}'s home city", "the city {x} is based in", "the city where {x} plays",
   "the city that {x} represents"],
  ["Which city is {x} based in?", "Where is {x} based?", "What city does {x} represent?",
   "In which city does {x} play?"])
R("building", "architect", "person",
  ["the architect of {x}", "{x}'s architect", "the person who designed {x}", "the architect who designed {x}",
   "the designer of {x}", "whoever designed {x}"],
  ["Who designed {x}?", "Who is the architect of {x}?", "By whom was {x} designed?", "Who was {x}'s architect?"])
R("building", "city", "city",
  ["the city where {x} stands", "the city {x} is in", "the location of {x}", "the city in which {x} is located",
   "the city that {x} is in", "{x}'s city"],
  ["Where is {x}?", "In which city is {x}?", "Which city is {x} located in?", "Where does {x} stand?"])
R("building", "owner", "company",
  ["the owner of {x}", "the company that owns {x}", "{x}'s owner", "the firm which operates {x}",
   "the landlord of {x}", "the operator of {x}"],
  ["Who owns {x}?", "Which company owns {x}?", "Who operates {x}?", "Who is the landlord of {x}?"])
R("league", "country", "country",
  ["the country where {x} is based", "the country {x} is organised in", "the country in which {x} is played",
   "{x}'s home country", "the country that hosts {x}"],
  ["In which country is {x} based?", "Where is {x} played?", "Which country hosts {x}?",
   "What country is {x} organised in?"])
R("league", "sponsor", "company",
  ["the title sponsor of {x}", "{x}'s sponsor", "the company that sponsors {x}", "the main sponsor of {x}",
   "the brand which sponsors {x}", "{x}'s broadcaster"],
  ["Who sponsors {x}?", "Which company sponsors {x}?", "Who is the title sponsor of {x}?", "Who broadcasts {x}?"])
R("university", "president", "person",
  ["the president of {x}", "{x}'s president", "the person who heads {x}", "the vice-chancellor of {x}",
   "the dean of {x}", "{x}'s chancellor", "the head of {x}"],
  ["Who is the president of {x}?", "Who heads {x}?", "Who is {x}'s vice-chancellor?", "Who is the dean of {x}?"])
R("university", "city", "city",
  ["the city where {x} is located", "the city {x} is in", "the location of {x}", "{x}'s home city",
   "the city in which {x} sits", "the town that hosts {x}"],
  ["Where is {x}?", "In which city is {x} located?", "Which city is {x} in?", "Where is {x} located?"])
R("university", "founder", "person",
  ["the founder of {x}", "{x}'s founder", "the person who founded {x}", "the person who established {x}",
   "the benefactor {x} is named after"],
  ["Who founded {x}?", "By whom was {x} founded?", "Who established {x}?", "Who is {x} named after?"])

# ---- work: software, teams, projects ------------------------------------------------------------------------------
R("service", "team", "devteam",
  ["the team that owns {x}", "{x}'s owning team", "the team responsible for {x}", "the team which maintains {x}",
   "the owners of {x}", "the squad that runs {x}", "the team behind {x}", "the team that built {x}"],
  ["Which team owns {x}?", "Who owns {x}?", "Who maintains {x}?", "Which team is responsible for {x}?",
   "Who built {x}?"])
R("service", "dependency", "service",
  ["the service {x} depends on", "the database {x} uses", "{x}'s upstream service", "the service that {x} calls",
   "the datastore behind {x}", "the queue {x} reads from", "the service which {x} talks to",
   "the database that backs {x}"],
  ["What does {x} depend on?", "Which database does {x} use?", "Which service does {x} call?",
   "What datastore is behind {x}?", "Which queue does {x} read from?"])
R("service", "oncall", "person",
  ["the engineer on call for {x}", "{x}'s on-call engineer", "the person who is on call for {x}",
   "the maintainer of {x}", "{x}'s tech lead", "the person that last deployed {x}", "whoever wrote {x}",
   "the author of {x}"],
  ["Who is on call for {x}?", "Who maintains {x}?", "Who is the tech lead of {x}?", "Who last deployed {x}?",
   "Who wrote {x}?"])
R("service", "repo", "lit",
  ["the repo where {x} lives", "{x}'s repository", "the language {x} is written in", "the port {x} listens on",
   "the region {x} is deployed in", "{x}'s deploy schedule", "the version of {x}"],
  ["Which repo is {x} in?", "What language is {x} written in?", "Which port does {x} listen on?",
   "Where is {x} deployed?", "When does {x} get deployed?", "What version is {x} on?"])
R("devteam", "lead", "person",
  ["the lead of {x}", "{x}'s lead", "the manager of {x}", "the person who leads {x}", "{x}'s manager",
   "the person that runs {x}", "the engineering manager of {x}", "{x}'s product owner"],
  ["Who leads {x}?", "Who is the lead of {x}?", "Who manages {x}?", "Who runs {x}?", "Who is {x}'s product owner?"])
R("devteam", "office", "city",
  ["the office where {x} sits", "the city {x} is based in", "{x}'s office", "the city where {x} works from",
   "the location of {x}"],
  ["Where is {x} based?", "Which office does {x} sit in?", "Where does {x} work from?", "In which city is {x}?"])
R("devteam", "channel", "lit",
  ["the Slack channel of {x}", "{x}'s Slack channel", "the channel {x} uses", "the standup time of {x}",
   "{x}'s sprint length", "the budget of {x}"],
  ["What is the Slack channel of {x}?", "Which channel does {x} use?", "When does {x} have standup?",
   "How long are {x}'s sprints?"])
R("project", "client", "company",
  ["the client for {x}", "{x}'s client", "the customer behind {x}", "the company that commissioned {x}",
   "the client who ordered {x}", "the vendor for {x}", "the agency working on {x}"],
  ["Who is the client for {x}?", "Which company commissioned {x}?", "Who ordered {x}?",
   "Which vendor is working on {x}?"])
R("project", "pm", "person",
  ["the project manager of {x}", "{x}'s project manager", "the person who leads {x}", "the owner of {x}",
   "the person responsible for {x}", "{x}'s lead", "the person that signed off {x}"],
  ["Who manages {x}?", "Who is the project manager of {x}?", "Who leads {x}?", "Who is responsible for {x}?",
   "Who signed off {x}?"])
R("project", "team", "devteam",
  ["the team working on {x}", "the team that delivers {x}", "{x}'s team", "the team assigned to {x}",
   "the squad which picked up {x}"],
  ["Which team is working on {x}?", "Who is delivering {x}?", "Which team was assigned to {x}?",
   "Which squad picked up {x}?"])
R("project", "deadline", "lit",
  ["the deadline for {x}", "{x}'s deadline", "the budget of {x}", "{x}'s budget", "the status of {x}",
   "the date {x} is due", "the start date of {x}"],
  ["When is {x} due?", "What is the deadline for {x}?", "What is the budget of {x}?", "What is the status of {x}?",
   "When did {x} start?"])
R("pet", "vet", "person",
  ["the vet who treats {x}", "{x}'s vet", "the vet of {x}", "the person who walks {x}", "{x}'s dog walker",
   "the breeder {x} came from"],
  ["Who is {x}'s vet?", "Which vet treats {x}?", "Who walks {x}?", "Which breeder did {x} come from?"])
R("pet", "breed", "lit",
  ["the breed of {x}", "{x}'s breed", "the age of {x}", "{x}'s favourite toy", "the food {x} eats"],
  ["What breed is {x}?", "How old is {x}?", "What does {x} eat?", "What is {x}'s favourite toy?"])

R("river", "source", "country",
  ["the country where {x} rises", "the country in which {x} has its source", "the country {x} starts in",
   "the country that {x} rises in"],
  ["Where does {x} rise?", "In which country does {x} have its source?", "In which country is the source of {x}?",
   "Which country does {x} start in?"])
R("river", "mouth", "lit",
  ["the length of {x}", "{x}'s length", "the sea {x} flows into", "the mouth of {x}"],
  ["How long is {x}?", "Which sea does {x} flow into?", "Where is the mouth of {x}?", "What is the length of {x}?"])
R("city", "river", "river",
  ["the river that flows through {x}", "{x}'s main river", "the main river of {x}", "the river {x} stands on",
   "the river which runs through {x}"],
  ["Which river flows through {x}?", "What river is {x} on?", "What is the main river of {x}?",
   "Which river runs through {x}?"])

# One-step questions that go through a noun for the act or the post ("the office of mayor in X", "the production of
# X", "X's doctorate"). The noun names no second thing to look up, so they add no step.
MORE_Q = {
    ("city", "mayor"): ["Who holds the office of mayor in {x}?", "Who holds the mayoralty of {x}?",
                        "Who occupies the mayor's office in {x}?", "Who serves as {x}'s mayor?",
                        "Who has the job of mayor in {x}?"],
    ("person", "mentor"): ["Who supervised {x}'s doctorate?", "Who oversaw the thesis of {x}?",
                           "Who guided {x}'s research?"],
    ("film", "studio"): ["What company was behind the production of {x}?", "Who handled the distribution of {x}?",
                         "Which studio took on the making of {x}?"],
    ("film", "star"): ["Who stars in the lead role of {x}?", "Who plays the title role in {x}?",
                       "Who has the main part in {x}?"],
    ("film", "director"): ["Who was in the director's chair for {x}?", "Who handled the direction of {x}?"],
    ("building", "architect"): ["Which architect drew up the plans for {x}?",
                                "Who was responsible for the design of {x}?", "Who did the drawings for {x}?"],
    ("building", "owner"): ["Who has ownership of {x}?", "Who holds the lease on {x}?"],
    ("company", "founder"): ["Who was responsible for the founding of {x}?", "Who was behind the creation of {x}?",
                             "Who is credited with the founding of {x}?"],
    ("company", "ceo"): ["Who holds the position of CEO at {x}?", "Who serves as {x}'s CEO?",
                         "Who serves as chief executive of {x}?", "Who holds the top job at {x}?",
                         "Who occupies the role of CEO at {x}?"],
    ("company", "hq"): ["Which city is home to the head office of {x}?", "Where is the seat of {x}?"],
    ("product", "maker"): ["Who handles the manufacturing of {x}?",
                           "Which company is responsible for the development of {x}?",
                           "Who is behind the production of {x}?"],
    ("product", "designer"): ["Who is credited with the invention of {x}?", "Who came up with the design of {x}?"],
    ("book", "author"): ["Who is credited with the writing of {x}?", "Who is credited as the author of {x}?"],
    ("book", "publisher"): ["Who handled the publication of {x}?", "Which house brought out the first edition of {x}?"],
    ("university", "president"): ["Who serves as {x}'s president?", "Who holds the presidency of {x}?",
                                  "Who occupies the post of president at {x}?"],
    ("university", "founder"): ["Who is credited with the founding of {x}?"],
    ("country", "head"): ["Who holds the office of president in {x}?", "Who serves as the head of state of {x}?",
                          "Who holds the presidency of {x}?", "Who has the role of prime minister in {x}?"],
    ("country", "capital"): ["Which city serves as the capital of {x}?", "Which city has the status of capital in {x}?"],
    ("team", "coach"): ["Who holds the job of head coach at {x}?", "Who serves as {x}'s coach?",
                        "Who has the captaincy of {x}?", "Who wears the captain's armband for {x}?"],
    ("service", "team"): ["Who has ownership of {x}?", "Which team handles the maintenance of {x}?",
                          "Who has responsibility for the upkeep of {x}?"],
    ("service", "oncall"): ["Who has on-call duty for {x}?", "Who did the last deploy of {x}?"],
    ("devteam", "lead"): ["Who has the role of lead on {x}?", "Who serves as {x}'s manager?",
                          "Who holds the position of lead in {x}?"],
    ("project", "pm"): ["Who has responsibility for the delivery of {x}?", "Who is in charge of the planning of {x}?",
                        "Who gave the sign-off for {x}?"],
    ("person", "birthplace"): ["Which city was the place of {x}'s birth?", "What was the location of {x}'s birth?"],
    ("person", "manager"): ["Who serves as {x}'s manager?", "Who acts as the manager of {x}?",
                            "Who does the performance reviews for {x}?"],
    ("person", "spouse"): ["Who is {x}'s partner in marriage?", "Who shares a marriage with {x}?"],
    ("league", "sponsor"): ["Who holds the naming rights to {x}?", "Which company has the title sponsorship of {x}?"],
    ("band", "singer"): ["Who handles lead vocals for {x}?", "Who has the role of frontman in {x}?"],
}
for _k, _v in MORE_Q.items():
    REL[_k]["q"] += _v

UNSEEN = {("person", "mentor"), ("company", "investor"), ("film", "studio"), ("band", "label"),
          ("building", "owner"), ("service", "oncall"), ("project", "team"), ("league", "sponsor"),
          ("university", "founder"), ("pet", "vet")}

# ---- names --------------------------------------------------------------------------------------------------------
FIRST = ("Priya Arjun Meera Rohan Ananya Vikram Kavya Dev Nisha Imran Fatima Yusuf Chen Mei Hiro Yuki Sofia Mateo "
         "Lucia Diego Emma Liam Olivia Noah Ava Ethan Mia Lucas Amara Kwame Zainab Tunde Ingrid Lars Freya Anders "
         "Chloe Hugo Elena Marco Giulia Pavel Katya Omar Layla Sana Tariq Hannah Jonas Aiko Kenji Min-jun Seo-yeon "
         "Thabo Naledi Camila Thiago Isla Finn Niamh Rhys Siobhan Callum Dana Lee Sam Alex Jordan Taylor Morgan "
         "Rachel Daniel Grace Peter Nina Oscar Ruth Simon Tessa Victor Wendy Xavier Yara Zane").split()
LAST = ("Sharma Iyer Kapoor Mehta Banerjee Reddy Khan Hussain Ali Wang Li Zhang Tanaka Sato Kim Park Nguyen Tran "
        "Garcia Rodriguez Fernandez Silva Costa Smith Johnson Brown Miller Davis Wilson Okafor Mensah Adeyemi "
        "Nkosi Dlamini Johansson Nielsen Berg Dubois Laurent Rossi Bianchi Novak Petrov Haddad Rahman Schmidt "
        "Weber Murphy O'Brien McAllister van der Berg de la Cruz St. James Fitzgerald Whitaker Lindqvist Okonkwo "
        "Castellanos Abernathy Thackeray Delacroix").split()
LAST = [x for x in LAST if x not in ("van", "der", "de", "la", "St.")] + ["van der Berg", "de la Cruz", "St. James"]
ROLE_LEAF = ["my sister", "my manager", "my brother", "our landlord", "my dad", "my mum", "my wife", "my husband",
             "my boss", "my best friend", "our CTO", "my cousin", "my flatmate", "my co-founder", "our accountant",
             "my daughter", "my neighbour", "my doctor"]
SYL = "nor vel kira zen alto brio cald dax ember fyn gala hex ilo juno kest lumo mira nexa orin pyx quill rivo " \
      "sable tavo umbra vant wren xylo yarrow zuma arbo belt cinder dune".split()
CO_TAIL = ["", "", " Inc", " Ltd", " Labs", " Group", " & Sons", " Systems", " Capital", " Holdings", " Co",
           " Technologies", " Partners", " Foods", " Motors", " Bank", " Studios", " Health", ".io", " AI"]
POOL = {
    "company": ["Bank of America", "McDonald's", "Procter & Gamble", "Levi's", "Marks and Spencer",
                "House of Fraser", "Ben & Jerry's", "Johnson & Johnson", "Trader Joe's", "Rolls-Royce", "7-Eleven",
                "3M", "the Tata Group", "Northwind Traders", "Acme Corp", "Globex", "Initech", "Hooli",
                "Bed Bath & Beyond", "the Walt Disney Company", "Lloyd's of London", "Sainsbury's", "Wendy's",
                "Who Gives A Crap", "Whole Foods", "Bank of Baroda", "Children's Place", "Men's Wearhouse",
                "the Body Shop", "Standard Chartered", "Infosys", "Stripe", "Figma", "Zerodha", "Razorpay"],
    "city": ["Rio de Janeiro", "Stratford-upon-Avon", "Dar es Salaam", "Salt Lake City", "The Hague", "St. John's",
             "King's Lynn", "Port of Spain", "Ho Chi Minh City", "Pune", "Kochi", "Lisbon", "Osaka", "Nairobi",
             "Buenos Aires", "New York", "San Francisco", "Cape Town", "St. Petersburg", "Newcastle upon Tyne",
             "Bengaluru", "Hyderabad", "Kraków", "Zürich", "Montréal", "Truth or Consequences", "Lagos", "Accra",
             "Tallinn", "Reykjavík", "Chiang Mai", "Fort Worth", "Bishop's Stortford", "Westward Ho"],
    "country": ["the United States", "the Democratic Republic of the Congo", "Trinidad and Tobago", "the Netherlands",
                "the United Kingdom", "India", "Japan", "Brazil", "South Africa", "New Zealand", "the Philippines",
                "Côte d'Ivoire", "Bosnia and Herzegovina", "the Republic of Ireland", "Kenya", "Viet Nam",
                "the United Arab Emirates", "Saint Kitts and Nevis", "Papua New Guinea", "Chile", "Norway",
                "the Isle of Man", "Sri Lanka", "Portugal"],
    "product": ["the iPhone 15", "the Model 3", "Galaxy S24", "the Kindle", "PlayStation 5", "World of Warcraft",
                "Call of Duty", "Sea of Thieves", "the ThinkPad X1", "Photoshop", "the Roomba", "Notion",
                "the Pixel 9", "Excel", "the Quest 3", "League of Legends", "The Legend of Zelda", "the Apple Watch",
                "the Instant Pot", "Guitar Hero", "Where's Wally", "the Nintendo Switch", "Post-it Notes",
                "the Thermomix", "Assassin's Creed"],
    "team": ["Manchester United", "the Golden State Warriors", "Queen of the South", "Heart of Midlothian",
             "Nottingham Forest", "the Mumbai Indians", "Real Madrid", "the All Blacks", "Brighton & Hove Albion",
             "the New York Yankees", "Paris Saint-Germain", "the Chennai Super Kings", "Bayern Munich",
             "the Toronto Maple Leafs", "Wolverhampton Wanderers", "the Kolkata Knight Riders", "Boca Juniors",
             "the Green Bay Packers", "St Johnstone", "Queen's Park Rangers"],
    "university": ["the University of Cape Town", "King's College London", "the Massachusetts Institute of Technology",
                   "St Andrews", "the London School of Economics", "the College of William & Mary", "IIT Bombay",
                   "the University of Tokyo", "Jadavpur University", "the Sorbonne", "ETH Zürich",
                   "the University of the Witwatersrand", "Queen's University Belfast", "Trinity College Dublin",
                   "the School of Oriental and African Studies", "the Indian Institute of Science",
                   "St. Xavier's College", "the University of Texas at Austin", "Imperial College London"],
    "book": ["The Lord of the Rings", "A Tale of Two Cities", "The Count of Monte Cristo", "Of Mice and Men",
             "The Wind in the Willows", "One Hundred Years of Solitude", "Gone Girl", "The Handmaid's Tale",
             "Sophie's Choice", "Charlotte's Web", "The God of Small Things", "Midnight's Children",
             "The Catcher in the Rye", "Where the Crawdads Sing", "The Man Who Mistook His Wife for a Hat",
             "Tinker Tailor Soldier Spy", "The Sense of an Ending", "A Suitable Boy", "The Name of the Rose",
             "Love in the Time of Cholera", "The Importance of Being Earnest", "Angela's Ashes",
             "The Hitchhiker's Guide to the Galaxy", "Lord of the Flies",
             "As I Lay Dying", "Their Eyes Were Watching God", "I Know Why the Caged Bird Sings", "Never Let Me Go",
             "Things Fall Apart", "Go Tell It on the Mountain", "A Portrait of the Artist as a Young Man",
             "The Heart Is a Lonely Hunter", "Far from the Madding Crowd", "All Quiet on the Western Front",
             "Kafka on the Shore", "Half of a Yellow Sun", "To Kill a Mockingbird", "Waiting for Godot"],
    "film": ["The Silence of the Lambs", "Guardians of the Galaxy", "Schindler's List", "The Wizard of Oz",
             "Pan's Labyrinth", "Ocean's Eleven", "Where the Wild Things Are", "The Man Who Knew Too Much",
             "Planet of the Apes", "The Shape of Water", "Raiders of the Lost Ark", "Lawrence of Arabia",
             "Rosemary's Baby", "The King's Speech", "Howl's Moving Castle", "Life of Pi", "City of God",
             "The Bridge on the River Kwai", "Who Framed Roger Rabbit", "Children of Men", "Inception",
             "The Lives of Others", "Dawn of the Dead", "Bridget Jones's Diary", "No Country for Old Men",
             # titles that read like part of a sentence
             "Gone with the Wind", "Call Me by Your Name", "How to Train Your Dragon", "There Will Be Blood",
             "Do the Right Thing", "Catch Me If You Can", "Stand by Me", "Meet Me in St. Louis", "Eat Pray Love",
             "What We Do in the Shadows", "Everything Everywhere All at Once", "We Need to Talk About Kevin",
             "Singin' in the Rain", "Once Upon a Time in the West", "Lost in Translation", "Back to the Future",
             "Kill Bill", "Die Hard", "Fiddler on the Roof", "A Room with a View", "Bring It On", "Being There",
             "Kiss Me Deadly", "Paris, Texas", "My Neighbor Totoro", "Up in the Air", "Out of Africa", "Get Out"],
    "band": ["Florence and the Machine", "Queens of the Stone Age", "Guns N' Roses", "Rage Against the Machine",
             "The Who", "Destiny's Child", "The Mamas & the Papas", "System of a Down", "Mumford & Sons",
             "Echo & the Bunnymen", "Earth, Wind & Fire", "Indian Ocean", "Portishead", "Bombay Bicycle Club",
             "The Velvet Underground", "Jane's Addiction", "Toad the Wet Sprocket", "Hootie & the Blowfish",
             "Sly and the Family Stone", "Kings of Leon", "Belle and Sebastian", "The War on Drugs"],
    "building": ["the Tower of London", "St Paul's Cathedral", "the Palace of Westminster", "Madison Square Garden",
                 "the Gateway of India", "the Burj Khalifa", "the Sydney Opera House", "the Hall of Mirrors",
                 "the Empire State Building", "Eden Gardens", "Lord's Cricket Ground", "the Temple of Heaven",
                 "the Church of the Holy Sepulchre", "Wankhede Stadium", "the Shard", "St. Mark's Basilica",
                 "the Leaning Tower of Pisa", "the Bank of England building", "King's Cross station"],
    "league": ["the Premier League", "La Liga", "the Big Bash League", "Serie A", "the NBA", "the Bundesliga",
               "the Indian Premier League", "Major League Soccer", "the Six Nations", "Ligue 1", "the NFL",
               "the Pro Kabaddi League", "the County Championship", "the Champions League", "the Ranji Trophy"],
    "service": ["billing-service", "auth-api", "the payments service", "checkout", "user-db", "the search indexer",
                "notifications-worker", "the login page", "orders_v2", "the recommendation engine", "gateway",
                "the data pipeline", "invoice-generator", "the mobile app", "ledger", "the admin dashboard",
                "image-resizer", "the reporting job", "session-store", "the webhook relay", "fraud-check",
                "the onboarding flow", "email-sender", "the pricing API", "inventory-sync"],
    "devteam": ["the platform team", "Team Falcon", "the growth squad", "the SRE team", "Payments Infra",
                "the data team", "the mobile team", "Team Rocket", "the design team", "the security team",
                "Core Services", "the checkout squad", "the ML team", "Developer Experience", "the support team",
                "Team Orion", "the finance team", "the trust and safety team"],
    "project": ["Project Apollo", "the website redesign", "the Q3 migration", "Project Blue Book",
                "the onboarding revamp", "the Kubernetes move", "Project Halo", "the pricing experiment",
                "the office relocation", "the SOC 2 audit", "Project Nightingale", "the annual report",
                "the database upgrade", "the rebrand", "Project Lighthouse", "the hiring plan", "the app rewrite",
                "the Diwali campaign", "the search rewrite", "Project Kestrel"],
    "river": ["the Thames", "the Ganges", "the Vistula", "the Rio Grande", "the Yamuna", "the Danube", "the Nile",
              "the Mekong", "the River Cam", "the Seine", "the Hooghly", "the St. Lawrence", "the Orange River",
              "the Tigris", "the Mississippi", "the Brahmaputra"],
    "pet": ["Biscuit", "Mr. Whiskers", "Luna", "Simba", "Mango", "Captain", "Tofu", "Bruno", "Pepper", "Sir Barksalot",
            "Chai", "Moose", "Laddoo", "Shadow", "Ginger", "Queenie"],
}
DECOR = {"film": ["the film {n}", "the movie {n}"], "book": ["the novel {n}", "the book {n}"],
         "band": ["the band {n}"], "city": ["the city of {n}"], "company": ["the company {n}"],
         "service": ["the {n} service"], "pet": ["{n} the dog"], "team": ["the team {n}"]}

# one-step questions of the kind people ask a personal memory: never a nested phrase
CHAT = [
    "What did {p} say about {topic}?", "When did I last {act}?", "What is my favourite {thing}?",
    "How many {things} does {p} have?", "Did {p} ever visit {city}?", "What are {p}'s hobbies?",
    "Why did {p} leave {co}?", "How long has {p} lived in {city}?", "What did {p} and {p2} talk about on {day}?",
    "Is {p} allergic to anything?", "When is my next appointment with {p}?", "What did I promise {p}?",
    "What was I working on {day}?", "Which {thing} did {p} recommend?", "How does {p} take their coffee?",
    "What time is the meeting with {co}?", "Did I pay {p} back?", "What gift did {p} give {p2}?",
    "Where did {p} and I first meet?", "When does {p} start at {co}?", "What did we decide about {topic}?",
    "Why did we choose {co} over {co2}?", "Who was at dinner on {day}?", "What is the wifi password?",
    "How much did I spend on {topic}?", "What was the name of that {thing} in {city}?",
    "Has {p} finished {topic}?", "What do I need to bring on {day}?", "When did {p} move to {city}?",
    "What's the plan for {day}?", "Which {thing} do I like more?", "What did {p} think of {film}?",
    "Who told me about {topic}?", "what did {p} say", "remind me what {p} wanted", "how was {p}'s trip to {city}",
    "What were the action items from the call with {co}?", "Is the deal with {co} still on?",
    "When was the last time {p} and {p2} spoke?", "Do I owe {p} anything?",
    "What is the difference between {co} and {co2}?", "Which is bigger, {city} or {city2}?",
    "Are {p} and {p2} related?", "Do {p} and {p2} work at the same company?",
    # a possessive on an event or a piece of work is not a second thing to look up
    "Who approved {p}'s promotion?", "Who examined {p}'s thesis?", "Who officiated {p}'s wedding?",
    "Who paid for {p}'s trip?", "Who wrote {p}'s biography?", "Who funded {co}'s expansion?", "Who led {co}'s IPO?",
    "Who supervised {p}'s PhD?", "Who organised {p}'s farewell?", "Who reviewed {p}'s pull request?",
    "Who signed {p}'s contract?", "Who handled {co}'s audit?", "When was {p}'s surgery?", "Where was {p}'s wedding?",
    "Who catered {p}'s birthday party?", "Who edited {p}'s first book?", "Who covered {p}'s shift on {day}?",
    "Who ran {co}'s last funding round?", "How did {p}'s interview go?", "Who is handling {co}'s migration?",
]
TOPIC = ["the budget", "the wedding", "the launch", "her trip", "the move", "the interview", "the renovation",
         "the contract", "the holiday", "the new job", "the pricing change", "the migration", "the offsite"]
ACT = ["visit the dentist", "call my mother", "back up the laptop", "go running", "renew the passport",
       "service the car", "pay the rent", "see the physio", "water the plants"]
THING = ["restaurant", "book", "podcast", "coffee shop", "laptop", "hotel", "recipe", "gym", "bakery", "series"]
DAY = ["Monday", "Friday", "the 3rd", "Tuesday night", "the weekend", "my birthday", "last Thursday"]

FRAME = {  # around a final noun phrase; {np} keeps its own article
    "person": ["Who is {np}?", "Who's {np}?", "Who was {np} again?", "Do you know who {np} is?",
               "Tell me who {np} is.", "Any idea who {np} is?", "What is the name of {np}?", "Name {np}.",
               "What's {np} called?", "{np}?", "Can you tell me the name of {np}?", "I need the name of {np}."],
    "other": ["What is {np}?", "What's {np}?", "What was {np} again?", "Do you know {np}?", "Tell me {np}.",
              "Any idea what {np} is?", "What is the name of {np}?", "Name {np}.", "{np}?", "Can you tell me {np}?",
              "I need {np}.", "Remind me of {np}.", "Could you look up {np}?", "I'm looking for {np}."],
}
PREFIX = ["Remind me, ", "Tell me, ", "I keep forgetting: ", "One thing I need to check: ", "Do you know ",
          "Can you tell me ", "Any idea ", "Help me out: ", "Hey, ", "Quick question: ", "One more thing: ", "Also, ", "Sorry, ", "OK so ", "Wait, ", "And ",
          "By the way, ", "Just checking: ", "Remind me, "]
SUFFIX = [" right now", " these days", " at the moment", " currently", " as of today", " again", " exactly"]


def poss(x):
    if x.endswith("'s"):                 # McDonald's CEO, not McDonald's' CEO
        return x
    return x + ("'" if x.endswith("s") else "'s")


def fill(t, x):
    return t.replace("{x}'s", poss(x)).replace("{x}", x)


def np_kind(t):
    if t.startswith("{x}'s"):
        return "poss"
    return "of" if t.endswith("{x}") else "rel"


def bare_relative(t):
    if t.endswith("{x}") or t.startswith("{x}"):
        return False
    head = " %s " % t.split("{x}")[0]
    return not any(w in head for w in (" where ", " which ", " that ", " who ", " whose ", " whoever "))


def allowed(t, inner):
    """Keep the wording readable: no possessive or bare relative around a long inner phrase."""
    if "{x}'s" in t and inner not in ("name", "poss"):
        return False
    if bare_relative(t) and inner == "rel":
        return False
    return True


class Names:
    def __init__(self, rng, real):
        self.rng, self.real = rng, real

    def person(self):
        r = self.rng.random()
        if r < 0.07:
            return self.rng.choice(ROLE_LEAF)
        if r < 0.30:
            return self.rng.choice(FIRST)
        if r < 0.36:
            return self.rng.choice(["Dr. ", "Prof. ", "Mr. ", "Ms. ", "Aunt ", "Uncle "]) + self.rng.choice(LAST)
        return self.rng.choice(FIRST) + " " + self.rng.choice(LAST)

    def invented(self, t):
        a = self.rng.choice(SYL)
        b = self.rng.choice(SYL)
        word = (a + b).capitalize()
        if t == "company":
            return word + self.rng.choice(CO_TAIL)
        if t == "city":
            return self.rng.choice(["", "", "New ", "Port ", "San ", "St. ", "Fort "]) + word
        if t == "country":
            return self.rng.choice(["", "", "the Republic of ", "the Kingdom of ", "the Federation of "]) + \
                word + self.rng.choice(["ia", "land", "stan", ""])
        if t == "product":
            return self.rng.choice(["", "the "]) + word + self.rng.choice(["", " " + str(self.rng.randint(2, 15)),
                                                                          " Pro", " X", " Mini"])
        if t == "team":
            return self.rng.choice(["", "the "]) + word + self.rng.choice([" FC", " United", " City", " Tigers",
                                                                          " Rovers", " Kings"])
        if t == "university":
            return self.rng.choice(["the University of " + word, word + " University", word + " College",
                                    "the " + word + " Institute of Technology"])
        if t in ("book", "film"):
            return self.rng.choice(["The " + word, word, "The " + word + " of " + b.capitalize(),
                                    a.capitalize() + " and " + b.capitalize(), "A " + word + " in Winter"])
        if t == "band":
            return self.rng.choice(["The " + word + "s", word, word + " and the " + b.capitalize() + "s"])
        if t == "building":
            return "the " + word + self.rng.choice([" Tower", " Arena", " Hall", " Stadium", " Centre"])
        if t == "league":
            return "the " + word + self.rng.choice([" League", " Cup", " Premier Division"])
        if t == "service":
            return self.rng.choice([a + "-" + b, a + "-service", "the " + a + " " + b + " API", a + "_" + b])
        if t == "devteam":
            return self.rng.choice(["Team " + word, "the " + a + " team", "the " + word + " squad"])
        if t == "river":
            return "the " + word + self.rng.choice(["", " River"])
        if t == "project":
            return self.rng.choice(["Project " + word, "the " + a + " rollout", "the " + word + " launch"])
        return word

    def of(self, t):
        if t == "person":
            return self.person()
        # the real-looking pool carries the tricky names; invented names stop the model memorising a list
        n = self.rng.choice(self.real[t]) if self.rng.random() < 0.55 else self.invented(t)
        if t in DECOR and not n.startswith("the ") and self.rng.random() < 0.08:
            n = self.rng.choice(DECOR[t]).format(n=n)
        return n


def split_pools(rng):
    """Real-looking names: three quarters for training, the rest only for validation."""
    a, b = {}, {}
    for t, names in POOL.items():
        names = names[:]
        rng.shuffle(names)
        cut = max(1, len(names) // 4)
        b[t], a[t] = names[:cut], names[cut:]
    return a, b


def chain(rng, depth, rels):
    """A walk of `depth` relations; only the last may end in a plain value."""
    for _ in range(200):
        k = rng.choice(rels)
        keys, t = [], k[0]
        start = t
        ok = True
        for i in range(depth):
            opts = [r for r in rels if r[0] == t and (REL[r]["o"] != "lit" or i == depth - 1)]
            if not opts:
                ok = False
                break
            k = rng.choice(opts)
            keys.append(k)
            t = REL[k]["o"]
        if ok:
            return start, keys
    return None


def style(rng, q, span):
    """Casual variations that keep the marked phrase intact."""
    if rng.random() < 0.10 and q.endswith("?") and q[0] in "WHI":
        s = rng.choice(SUFFIX)
        q = q[:-1] + s + "?"
    if rng.random() < 0.12 and (span is None or not q.startswith(span)):
        low = q[0].lower() + q[1:] if not q.startswith(("I ", "I'm")) else q
        q = rng.choice(PREFIX) + low
    r = rng.random()
    if r < 0.10:
        q = q.rstrip("?.")
    if r < 0.07 or 0.5 < r < 0.56:
        q, span = q.lower(), (span.lower() if span else None)
    return q, span


def example(rng, names, rels, depth):
    c = chain(rng, depth, rels)
    if not c:
        return None
    start, keys = c
    x, kind, first, who = names.of(start), "name", None, 0
    for k in keys[:-1]:
        opts = [t for t in REL[k]["np"] if allowed(t, kind)]
        if not opts:
            return None
        t = rng.choice(opts)
        x, kind = fill(t, x), np_kind(t)
        if first is None:                       # the innermost phrase: the first one wrapped around the name
            first, who = x, int(REL[k]["o"] == "person")
    last = keys[-1]
    if rng.random() < 0.35:
        opts = [t for t in REL[last]["np"] if allowed(t, kind)]
        if not opts:
            return None
        np = fill(rng.choice(opts), x)
        q = rng.choice(FRAME["person" if REL[last]["o"] == "person" else "other"]).format(np=np)
    else:
        opts = [t for t in REL[last]["q"] if allowed(t, kind)]
        if not opts:
            return None
        q = fill(rng.choice(opts), x)
    q = q[0].upper() + q[1:]
    if first and q.lower().startswith(first.lower()):
        first = q[:len(first)]                  # the phrase opens the question, so it took the capital
    q, first = style(rng, q, first)
    return labelled(q, first, who, depth, "chain")


def labelled(q, span, who, depth, kind):
    """A row; "who" says whether the marked phrase stands for a person (the lookup asks "Who is ...?")."""
    row = {"q": q, "start": -1, "end": -1, "span": None, "who": 0, "depth": depth, "kind": kind}
    if span:
        if q.count(span) != 1:
            return None
        row["start"] = q.index(span)
        row["end"] = row["start"] + len(span)
        row["span"], row["who"] = span, who
    return row


def typo(rng, text):
    """One slip of the keyboard in a longer word: two letters swapped, one dropped or one doubled."""
    words = text.split(" ")
    idx = [i for i, w in enumerate(words) if len(w) >= 5 and w.isalpha()]
    if not idx:
        return text
    i = rng.choice(idx)
    w, k = words[i], rng.randrange(1, len(words[i]) - 2)
    words[i] = rng.choice([w[:k] + w[k + 1] + w[k] + w[k + 2:], w[:k] + w[k + 1:], w[:k] + w[k] + w[k:]])
    return " ".join(words)


PAIR = {  # two things in one question; the first nested phrase from the left is looked up first
    "person": ["Who is older, {a} or {b}?", "Do {a} and {b} work at the same company?", "Are {a} and {b} related?",
               "Did {a} and {b} ever meet?", "Is {a} taller than {b}?", "Do {a} and {b} live in the same city?",
               "Who joined first, {a} or {b}?", "Have {a} and {b} worked together?", "Does {a} know {b}?",
               "Who earns more, {a} or {b}?"],
    "city": ["Which is bigger, {a} or {b}?", "Is {a} closer than {b}?", "Are {a} and {b} in the same country?",
             "How far is {a} from {b}?", "Is it colder in {a} or in {b}?"],
    "company": ["Which is bigger, {a} or {b}?", "Did {a} buy {b}?", "Are {a} and {b} competitors?",
                "Is {a} older than {b}?", "Which was founded first, {a} or {b}?"],
}


def pair(rng, names, rels):
    """"Who is older, Dana's manager or the CEO of Acme?": mark the leftmost nested phrase."""
    t = rng.choice(list(PAIR))
    into = [k for k in rels if REL[k]["o"] == t]
    sides = []
    for _ in range(2):
        if rng.random() < 0.6:
            k = rng.choice(into)
            sides.append((fill(rng.choice([n for n in REL[k]["np"] if allowed(n, "name")]), names.of(k[0])), True))
        else:
            sides.append((names.of(t), False))
    (a, a_np), (b, b_np) = sides
    if a == b:
        return None
    q = rng.choice(PAIR[t]).format(a=a, b=b)
    span = a if a_np else b if b_np else None
    q, span = style(rng, q, span)
    return labelled(q, span, int(t == "person"), 2 if span else 1, "pair")


def chat(rng, names):
    t = rng.choice(CHAT)
    q = t.format(p=names.person(), p2=names.person(), topic=rng.choice(TOPIC), act=rng.choice(ACT),
                 thing=rng.choice(THING), things=rng.choice(THING) + "s", city=names.of("city"),
                 city2=names.of("city"), co=names.of("company"), co2=names.of("company"), day=rng.choice(DAY),
                 film=names.of("film"))
    q, _ = style(rng, q, None)
    return {"q": q, "start": -1, "end": -1, "span": None, "who": 0, "depth": 1, "kind": "chat"}


def make(rng, names, rels, n, chat_share=0.08):
    out, seen = [], set()
    while len(out) < n:
        r = rng.random()
        if r < chat_share:
            row = chat(rng, names)
        elif r < chat_share + 0.05:
            row = pair(rng, names, rels)
        else:
            depth = rng.choices([1, 2, 3, 4], [40, 35, 18, 7])[0]
            row = example(rng, names, rels, depth)
        if row and rng.random() < 0.06:          # a typo somewhere: before, inside or after the phrase
            if row["span"]:
                a, b, c = row["q"][:row["start"]], row["span"], row["q"][row["end"]:]
                part = rng.randrange(3)
                a, b, c = (typo(rng, a) if part == 0 else a, typo(rng, b) if part == 1 else b,
                           typo(rng, c) if part == 2 else c)
                row = labelled(a + b + c, b, row["who"], row["depth"], row["kind"])
            else:
                row["q"] = typo(rng, row["q"])
        if row and row["q"] not in seen:
            seen.add(row["q"])
            out.append(row)
    return out


def main():
    out = pathlib.Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 40000
    rng = random.Random(20261211)
    train_pool, val_pool = split_pools(rng)
    seen_rels = [k for k in REL if k not in UNSEEN]
    sets = {
        "train": make(rng, Names(rng, train_pool), seen_rels, n),
        "val_seen": make(rng, Names(rng, val_pool), seen_rels, 2000),
        # every chain here goes through at least one relation the training file never shows
        "val_unseen": [r for r in make(rng, Names(rng, val_pool), list(REL), 12000, chat_share=0.0)],
    }
    # questions from the relation spec files (spec_gen.py): set 6's wordings and Gemini's, 15% of relations held out
    import spec_gen
    srels, noun, snames = spec_gen.load()
    out_ids = spec_gen.held_out(srels)
    keep = {r.id for r in srels} - out_ids
    n_spec = int(n * 0.75)
    sets["train"] += spec_gen.Maker(rng, srels, noun, snames, Names(rng, train_pool), False, keep).make(n_spec)
    rng.shuffle(sets["train"])
    sets["val_spec_seen"] = spec_gen.Maker(rng, srels, noun, snames, Names(rng, val_pool), True, keep).make(2000)
    sets["val_spec_unseen"] = spec_gen.Maker(rng, srels, noun, snames, Names(rng, val_pool), True).make(2000, out_ids)
    unseen_np = {fill(t, "\0").split("\0")[0] + "|" + fill(t, "\0").split("\0")[-1]
                 for k in UNSEEN for t in REL[k]["np"] + REL[k]["q"]}

    def uses_unseen(q):
        return any(a.strip() and a.strip() in q and (not b.strip() or b.strip() in q)
                   for a, b in (s.split("|") for s in unseen_np))
    sets["val_unseen"] = [r for r in sets["val_unseen"] if uses_unseen(r["q"])][:2000]
    for name, rows in sets.items():
        with open(out / f"{name}.jsonl", "w", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        d = [sum(r["depth"] == i and r["kind"] == "chain" for r in rows) for i in (1, 2, 3, 4)]
        print(f"{name}: {len(rows)} rows, with a phrase {sum(r['start'] >= 0 for r in rows)}, "
              f"steps 1-4 {d}, chat {sum(r['kind'] == 'chat' for r in rows)}")


if __name__ == "__main__":
    main()
