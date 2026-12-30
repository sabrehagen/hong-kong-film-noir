// Public excerpts from the opening exchange. The six view descriptions omit file instructions.
export const opening = `This project was demo'd on X.

https://github.com/RezAIT00/agent-demos/tree/main/prompts/backyard-pov

Your goal is to recreate the final render locally on this machine using blender, but change the script to be at night leaving an apartment out into a neon lit city.

Use subagents where possible to parallelise work. Provide status updates every 15 mins with screenshots, percent completed, estimated time to completion, and how well progress is tracking against the estimate.

De-risk work early by testing each phase of development in small experiments to check the tools work as you expect. Once all is working as expected, proceed with high time/resource consuming tasks.

Use gpt 6.3 astra in light thinking mode for generating neon city references, and review it yourself for quality. Recommend any changes you see until the input reference images are a 9/10.`

export const firstViews = `First-person POV seated in a lived-in, slightly untidy apartment at night: warm amber floor/table lamp, coffee table with mug/books/remote, textured rug, jeans/knees at bottom edge (NO hands visible), neon cyan/magenta light filtering through blinds/curtains on the window ahead.

First-person POV looking through an open apartment front door out onto a rain-damp neon-lit city stoop and street at night: warm dim apartment hallway/kitchenette interior framing a glowing doorway where cyan, magenta, and sodium-amber neon light spills across the wet threshold.

First-person POV looking straight down at sneakers/jeans standing on rain-slicked urban sidewalk and wet asphalt at night: sharp fractured reflections of pink/cyan neon signs in puddles, concrete cracks, fallen damp leaves, painted curb, storm drain grate.

First-person POV looking steep upward from a tight urban neon street/alley at night: stacked vertical glowing neon signs (iconic abstract/symbolic/non-trademarked designs in cyan, hot pink, warm orange-red, electric blue), fire escapes, AC condenser units, overhead power lines, steam drifting into a misty dark blue-violet night sky.

First-person POV looking down/across a lived-in neon-lit city street/alley at night: glowing small ramen/noodle shopfront and laundromat/convenience window, humming glowing vending machine on the wet sidewalk, parked wet car/scooter reflecting neon, brick & concrete textures, steam vent, realistic night-photo exposure with subtle halation/glare.

First-person POV from the wet neon sidewalk looking back at the character's own apartment building entrance: worn brick/concrete ground-floor stoop with open apartment door glowing warm tungsten amber inside, upstairs apartment windows warmly lit, surrounded by cool cyan/magenta ambient city neon glow.`

export const starter = `Make a [duration] film in [tool] from [viewpoint]. The viewer moves from [start] through [place] to [end]. Keep [camera, continuity and creative constraints] fixed.

Test the risky parts on a short sequence first. Generate one reference for each key view. Repeat the same descriptions of recurring objects and use earlier views as inputs when the camera turns. Save the prompts and construction notes. Show me a contact sheet and wait for approval.

Use the approved sheet as the target. Render the same views from the scene. Ask independent reviewers to assess the picture and the underlying build separately. For each finding, name a frame, point to the evidence and propose a way to check the fix.

Keep a list of intentional differences. Change one thing at a time where possible, compare the same views again and check the movement between them before committing to the whole film.`
