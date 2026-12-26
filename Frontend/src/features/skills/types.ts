export interface Skill {
  id: number;
  name: string;
  aliases: string[];
  is_active: boolean;
}

export type SkillDetails = Pick<Skill, "name" | "aliases">;
