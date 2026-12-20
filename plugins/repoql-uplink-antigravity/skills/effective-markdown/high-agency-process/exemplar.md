---
description: How to decide whether to take a dependency or build the capability yourself, including the cost of changing your mind.
tags: [process, dependencies, ownership, replaceability, maintenance]
---

# Choosing Dependencies

What are you promising your users? Which parts of that promise would you be trusting someone else to keep?

You need a capability that a library already provides. You want the least costly way to meet that need for as long as people rely on it. Compare the work on both sides, including the work after the first release.

## How hard would it be to change your mind?

Imagine a library that draws previews for a drawing app. It's behind one method. A replacement can draw a slightly different preview, and you can regenerate every preview from the original drawing.

Now imagine the same library, still behind one method, writes the only copy of each customer's drawing. Ten years from now you want to replace it.

What would you have to carry forward in each case? How much of that can you find by looking for calls to the method?

## What would you have to own?

If you take the dependency, look at what it brings with it. Who maintains those pieces? If the maintainers stop tomorrow, what breaks first? What could you do about it?

If you build it, which mistakes have the library's maintainers already learned to avoid? How would your team discover those mistakes? What happens to a customer's drawings while you learn?

Which risk would you take if the library were the only implementation that reliably opened your customers' old files? What evidence would persuade you it actually could?

## What would settle the choice for your team?

You can put an interface around the library this afternoon. You can also spend that afternoon opening a sample of old drawings with a second implementation. Which uncertainty would each remove? Is there a more revealing experiment you could run?

When you explain the choice, what did you find that mattered enough to decide it? What change would make you revisit it?
