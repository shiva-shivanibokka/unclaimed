import { test } from "node:test";
import assert from "node:assert/strict";
import { AnswerError, applyAnswers, cardsByProgram, noneForTheRest, status, type Context } from "../src/tools.js";

// A small dictionary shaped like the engine's. Ids are made up on purpose: the code must
// take them (and which question gives the hours for hourly pay) from the dictionary.
const q = (id: string, type: string, extra = {}) =>
  ({ id, entity: "person", definition: `${id}.`, ask: "", clarifiers: [], answer: { type, ...extra } }) as any;
const questions = [
  q("wages", "money", { person_units: ["hour", "month", "year"], hours_from: "hours" }),
  q("hours", "number"),
  q("is_disabled", "bool"),
];
const ctx = {
  dictionary: { questions, structure: { zip: {}, county: {}, people: {} } },
  questions: new Map(questions.map((x) => [x.id, x])),
} as unknown as Context;
const household = () => ({ state: "CA", people: [{ id: "me", relationship: "head", age: 32 }] });

test("hourly pay works when hours come in the same call, in any order and either id form", async () => {
  const h = household();
  const said = await applyAnswers(ctx, h, [
    { question: "me.wages", person: "me", value: 18, unit: "hour" },
    { question: "me.hours", value: 30 },
  ]);
  assert.equal((h.people[0] as any).wages, 18 * 30 * 52);
  // Read-backs line up with the answers as given (hours were applied first).
  assert.match(said[0], /^wages: \$18 an hour/);
  assert.equal(said[1], "hours: 30");
});

test("an amount of zero needs no unit, any other amount does", async () => {
  // Models often answer "none" without a unit; refusing it derailed simulated screenings.
  const h = household();
  await applyAnswers(ctx, h, [{ question: "wages", person: "me", value: 0 }]);
  assert.equal((h.people[0] as any).wages, 0);
  await assert.rejects(applyAnswers(ctx, household(), [{ question: "wages", person: "me", value: 100 }]), /per what/);
});

test("a person id with a dot still finds the question", async () => {
  const h = { state: "CA", people: [{ id: "kid.1", relationship: "child", age: 16 }] };
  await applyAnswers(ctx, h, [{ question: "kid.1.is_disabled", value: true }]);
  assert.equal((h.people[0] as any).is_disabled, true);
});

test("ZIP and county are household fields, never filled with 'none'", async () => {
  const h: any = household();
  await applyAnswers(ctx, h, [{ question: "county", value: "LAKE_COUNTY_IL" }]);
  assert.equal(h.county, "LAKE_COUNTY_IL");
  assert.deepEqual(noneForTheRest(ctx, [{ question: "county" }], new Set()), []);
});

test("an id naming a different person is refused", async () => {
  await assert.rejects(applyAnswers(ctx, household(), [{ question: "kid.is_disabled", person: "me", value: true }]), AnswerError);
});

test("'none of the rest' fills what wasn't answered or declined with zero / no", () => {
  const asked = [{ question: "wages", person: "me" }, { question: "is_disabled", person: "me" }, { question: "hours", person: "me" }];
  const filled = noneForTheRest(ctx, asked, new Set(["me.hours"]));
  assert.deepEqual(filled, [
    { question: "wages", person: "me", value: 0 },
    { question: "is_disabled", person: "me", value: false },
  ]);
});

test("a program's plan is the card that lists it: programs applied for together share one", () => {
  const taxes = { programs: ["eitc", "ctc"], what: "x" };
  const c = { plans: { CA: { federal_tax_return: taxes, calfresh: { programs: ["snap"] } } } } as unknown as Context;
  const cards = cardsByProgram(c, "CA");
  assert.equal(cards.get("eitc"), cards.get("ctc"));
  assert.equal(cards.get("snap")?.programs[0], "snap");
  assert.equal(cardsByProgram(c, "IL").size, 0);
});

test("'likely' only when eligible with nothing open; an open answer makes it 'maybe' either way", () => {
  assert.equal(status({ eligible: true }), "likely");
  assert.equal(status({ eligible: true }, ["childcare_expenses"]), "maybe");
  assert.equal(status({ eligible: true }, undefined, ["if the utility is PG&E"]), "maybe");
  assert.equal(status({ eligible: false }, ["kid1.is_disabled"]), "maybe");
  assert.equal(status({ eligible: false }), "no");
});

test("an EMPTY list of open answers is not a condition, so 'likely' stays 'likely'", () => {
  // `conditionalOn || ifAlso` treated [] as a condition, because [] is truthy.
  // get_results builds exactly that whenever the engine reports a program under
  // next.unanswered with no keys, so a program with nothing open was published
  // as "maybe" and the screen offered "Ask me to check ..." with nothing to
  // check. The cases above only ever passed a non-empty list or undefined, so
  // they passed either way.
  assert.equal(status({ eligible: true }, []), "likely");
  assert.equal(status({ eligible: true }, [], []), "likely");
  assert.equal(status({ eligible: true }, [], ["if the utility is PG&E"]), "maybe");
  assert.equal(status({ eligible: true }, ["childcare_expenses"], []), "maybe");
  assert.equal(status({ eligible: false }, []), "no");
});
