USE task_hub;

INSERT INTO users (full_name, email, password_hash, role) VALUES
('Admin User', 'admin@taskhub.test', '$2y$10$aPJlwBF/gKml1ld7maGZ4eirjb6kl7LvcnfG/.8jkkwuAEVlv/TGi', 'admin'),
('Sara Member', 'sara@taskhub.test', '$2y$10$aPJlwBF/gKml1ld7maGZ4eirjb6kl7LvcnfG/.8jkkwuAEVlv/TGi', 'member'),
('Omar Member', 'omar@taskhub.test', '$2y$10$aPJlwBF/gKml1ld7maGZ4eirjb6kl7LvcnfG/.8jkkwuAEVlv/TGi', 'member');
INSERT INTO projects (title, description, owner_id, deadline) VALUES
('Web Development Course Project', 'Final project for the web development course.', 2, '2026-12-15'),
('Database Systems Assignment', 'ER diagram, normalization, and SQL queries.', 3, '2026-12-08');

INSERT INTO project_members (project_id, user_id) VALUES
(1, 2),
(1, 3),
(2, 3),
(2, 2);

INSERT INTO tasks (project_id, title, description, assigned_to, status, priority, due_date) VALUES
(1, 'Design database schema', 'Define tables and relationships.', 2, 'completed', 'high', '2026-11-27'),
(1, 'Build login system', 'Register, login, and logout with sessions.', 3, 'in_progress', 'high', '2026-12-01'),
(1, 'Create dashboard page', 'Stats cards and project list.', 2, 'pending', 'medium', '2026-12-04'),
(1, 'Write project report', 'Requirements, ERD, and screenshots.', 3, 'pending', 'low', '2026-12-09'),
(1, 'Fix overdue styling bug', 'Overdue tasks must be highlighted.', 2, 'pending', 'high', '2026-11-28'),
(2, 'Draw ER diagram', 'Entities, attributes, and relationships.', 3, 'completed', 'medium', '2026-11-26'),
(2, 'Normalize to 3NF', 'Show the steps in the document.', 2, 'in_progress', 'medium', '2026-12-02'),
(2, 'Write SQL queries', 'Joins, aggregates, and subqueries.', 3, 'pending', 'high', '2026-12-04');