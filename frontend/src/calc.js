// Daily calorie estimate: Mifflin-St Jeor BMR x activity, adjusted for the weight goal.
export const ACTIVITY = [
  ["sedentary", "Mostly sitting, little exercise", 1.2],
  ["light", "Light exercise 1 to 3 days a week", 1.375],
  ["moderate", "Moderate exercise 3 to 5 days a week", 1.55],
  ["active", "Hard exercise 6 to 7 days a week", 1.725],
];
export const PACES = [["0.25", "Gentle, 0.25 kg per week"], ["0.5", "Steady, 0.5 kg per week"]];
const KCAL_PER_KG = 7700;

export function validate({ age, height, weight, target }) {
  const e = {};
  const a = Number(age), h = Number(height), w = Number(weight), t = Number(target);
  if (!(a >= 18 && a <= 80)) e.age = "Enter an age from 18 to 80.";
  if (!(h >= 120 && h <= 230)) e.height = "Enter a height from 120 to 230 cm.";
  if (!(w >= 35 && w <= 250)) e.weight = "Enter a weight from 35 to 250 kg.";
  if (!(t >= 35 && t <= 250)) e.target = "Enter a target from 35 to 250 kg.";
  return e;
}

export function calcGoal({ sex, age, height, weight, target, activity, pace }) {
  const a = Number(age), h = Number(height), w = Number(weight), t = Number(target);
  const bmr = 10 * w + 6.25 * h - 5 * a + (sex === "male" ? 5 : -161);
  const factor = ACTIVITY.find((x) => x[0] === activity)[2];
  const tdee = bmr * factor;
  const diff = t - w;
  const rate = Number(pace);
  const direction = Math.abs(diff) < 0.5 ? "maintain" : diff < 0 ? "lose" : "gain";
  const adjust = direction === "maintain" ? 0 : Math.round((rate * KCAL_PER_KG) / 7);
  let goal = direction === "lose" ? tdee - adjust : direction === "gain" ? tdee + adjust : tdee;
  const floor = sex === "male" ? 1500 : 1200;
  const floored = direction === "lose" && goal < floor;
  if (floored) goal = floor;
  goal = Math.round(goal / 10) * 10;
  const realRate = direction === "lose" ? (tdee - goal) * 7 / KCAL_PER_KG : rate;
  const weeks = direction === "maintain" || realRate <= 0 ? 0 : Math.ceil(Math.abs(diff) / realRate);
  const targetBmi = t / Math.pow(h / 100, 2);
  return { bmr: Math.round(bmr), tdee: Math.round(tdee), goal, direction, weeks, floored, targetBmi: Math.round(targetBmi * 10) / 10, diff: Math.abs(Math.round(diff * 10) / 10) };
}
