<?php
if (session_status() === PHP_SESSION_NONE) {
    session_start();
}

require_once __DIR__ . '/../config/db.php';

function current_user_id(): int {
    return (int) ($_SESSION['user_id'] ?? 0);
}

function current_user_role(): string {
    return (string) ($_SESSION['role'] ?? 'member');
}

function is_admin(): bool {
    return current_user_role() === 'admin';
}

function require_admin(): void {
    if (!isset($_SESSION['user_id']) || !is_admin()) {
        header('Location: /project-task-hub/dashboard.php');
        exit;
    }
}

function csrf_token(): string {
    if (empty($_SESSION['csrf_token'])) {
        $_SESSION['csrf_token'] = bin2hex(random_bytes(32));
    }
    return $_SESSION['csrf_token'];
}

function csrf_field(): string {
    $token = htmlspecialchars(csrf_token(), ENT_QUOTES, 'UTF-8');
    return '<input type="hidden" name="csrf_token" value="' . $token . '">';
}

function verify_csrf(): bool {
    $token = $_POST['csrf_token'] ?? '';
    return is_string($token) && isset($_SESSION['csrf_token']) && hash_equals($_SESSION['csrf_token'], $token);
}

function get_accessible_projects(PDO $pdo, int $userId, string $role = 'member'): array {
    if ($role === 'admin') {
        $stmt = $pdo->query("
            SELECT 
                p.id,
                p.title,
                p.description,
                p.owner_id,
                p.deadline,
                u.full_name AS owner_name,
                COUNT(t.id) AS total_tasks,
                SUM(CASE WHEN t.status = 'completed' THEN 1 ELSE 0 END) AS completed_tasks
            FROM projects p
            LEFT JOIN users u ON p.owner_id = u.id
            LEFT JOIN tasks t ON t.project_id = p.id
            GROUP BY p.id
            ORDER BY p.created_at DESC, p.id DESC
        ");
        return $stmt->fetchAll();
    }

    $stmt = $pdo->prepare("
        SELECT
            p.id,
            p.title,
            p.description,
            p.owner_id,
            p.deadline,
            u.full_name AS owner_name,
            COUNT(t.id) AS total_tasks,
            SUM(CASE WHEN t.status = 'completed' THEN 1 ELSE 0 END) AS completed_tasks
        FROM projects p
        LEFT JOIN users u ON p.owner_id = u.id
        LEFT JOIN tasks t ON t.project_id = p.id
        WHERE p.owner_id = :uid
           OR p.id IN (SELECT project_id FROM project_members WHERE user_id = :uid2)
        GROUP BY p.id
        ORDER BY p.created_at DESC, p.id DESC
    ");
    $stmt->execute([
        'uid'  => $userId,
        'uid2' => $userId
    ]);
    return $stmt->fetchAll();
}

function get_task_stats(PDO $pdo, int $userId, string $role = 'member'): array {
    if ($role === 'admin') {
        $stmt = $pdo->query("
            SELECT
                SUM(CASE WHEN status = 'pending' THEN 1 ELSE 0 END) AS pending_count,
                SUM(CASE WHEN status = 'in_progress' THEN 1 ELSE 0 END) AS in_progress_count,
                SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END) AS completed_count,
                SUM(CASE WHEN status != 'completed' AND due_date IS NOT NULL AND due_date < CURDATE() THEN 1 ELSE 0 END) AS overdue_count
            FROM tasks
        ");
        $row = $stmt->fetch() ?: [];
    } else {
        $stmt = $pdo->prepare("
            SELECT
                SUM(CASE WHEN t.status = 'pending' THEN 1 ELSE 0 END) AS pending_count,
                SUM(CASE WHEN t.status = 'in_progress' THEN 1 ELSE 0 END) AS in_progress_count,
                SUM(CASE WHEN t.status = 'completed' THEN 1 ELSE 0 END) AS completed_count,
                SUM(CASE WHEN t.status != 'completed' AND t.due_date IS NOT NULL AND t.due_date < CURDATE() THEN 1 ELSE 0 END) AS overdue_count
            FROM tasks t
            WHERE t.project_id IN (
                    SELECT id FROM projects WHERE owner_id = :uid
                    UNION
                    SELECT project_id FROM project_members WHERE user_id = :uid2
                  )
               OR t.assigned_to = :uid3
        ");
        $stmt->execute([
            'uid'  => $userId,
            'uid2' => $userId,
            'uid3' => $userId
        ]);
        $row = $stmt->fetch() ?: [];
    }

    return [
        'pending'     => (int) ($row['pending_count'] ?? 0),
        'in_progress' => (int) ($row['in_progress_count'] ?? 0),
        'completed'   => (int) ($row['completed_count'] ?? 0),
        'overdue'     => (int) ($row['overdue_count'] ?? 0),
    ];
}