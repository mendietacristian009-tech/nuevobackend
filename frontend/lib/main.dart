import 'dart:convert';
import 'dart:async';
import 'dart:io';
import 'package:flutter/material.dart';
import 'package:flutter_map/flutter_map.dart';
import 'package:http/http.dart' as http;
import 'package:image_picker/image_picker.dart';
import 'package:latlong2/latlong.dart';

const appPrimary = Color(0xFF006D77);
const appSecondary = Color(0xFF3A86A8);
const appBackground = Color(0xFFF5FAFA);
const appText = Color(0xFF1C2B2D);
const appNotice = Color(0xFFFFE8A3);
const appSuccess = Color(0xFF2F9E75);
const appRisk = Color(0xFFC94C4C);
const appSurfaceTint = Color(0xFFE8F6F6);
const appBorder = Color(0xFFCFE3E3);

void main() => runApp(const SaludSexualApp());

class SaludSexualApp extends StatelessWidget {
  const SaludSexualApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      debugShowCheckedModeBanner: false,
      title: 'Salud Íntima Bolivia',
      theme: ThemeData(
        colorScheme: ColorScheme.fromSeed(
          seedColor: appPrimary,
          primary: appPrimary,
          secondary: appSecondary,
          surface: Colors.white,
          error: appRisk,
        ),
        scaffoldBackgroundColor: appBackground,
        cardTheme: CardThemeData(
          color: Colors.white,
          elevation: 1.5,
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
        ),
        useMaterial3: true,
      ),
      home: const ShellPage(),
    );
  }
}

class ApiClient {
  ApiClient(
      {this.baseUrl = const String.fromEnvironment('API_BASE_URL',
          defaultValue: 'http://127.0.0.1:8000')});
  final String baseUrl;

  Future<String> askChat(String message) async {
    final res = await http.post(
      Uri.parse('$baseUrl/chat/messages'),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({'message': message, 'locale': 'es-BO'}),
    );
    final data = jsonDecode(res.body) as Map<String, dynamic>;
    return '${data['answer']}\n\n${data['safety_notice']}';
  }

  Future<Map<String, dynamic>> analyzeImage(
    XFile image, {
    required LearningAudience audience,
    required bool consent,
  }) async {
    final req =
        http.MultipartRequest('POST', Uri.parse('$baseUrl/image/screening'));
    req.fields['consent'] = consent.toString();
    req.fields['audience'] =
        audience == LearningAudience.women ? 'women' : 'men';
    req.files.add(await http.MultipartFile.fromPath('image', image.path));
    final streamed = await req.send().timeout(const Duration(seconds: 25));
    return jsonDecode(await streamed.stream.bytesToString())
        as Map<String, dynamic>;
  }
}

class ShellPage extends StatefulWidget {
  const ShellPage({super.key});
  @override
  State<ShellPage> createState() => _ShellPageState();
}

class _ShellPageState extends State<ShellPage> {
  int index = 0;
  final api = ApiClient();

  @override
  Widget build(BuildContext context) {
    final pages = [
      HomeScreen(onOpen: (i) => setState(() => index = i)),
      ChatScreen(api: api),
      ImageDiagnosisScreen(api: api),
      const LearningScreen(),
      const CentersScreen(),
    ];
    return Scaffold(
      body: SafeArea(child: pages[index]),
      bottomNavigationBar: NavigationBar(
        selectedIndex: index,
        onDestinationSelected: (i) => setState(() => index = i),
        destinations: const [
          NavigationDestination(icon: Icon(Icons.home), label: 'Inicio'),
          NavigationDestination(
              icon: Icon(Icons.chat_bubble_outline), label: 'Chat'),
          NavigationDestination(
              icon: Icon(Icons.camera_alt_outlined), label: 'Imagen'),
          NavigationDestination(
              icon: Icon(Icons.menu_book_outlined), label: 'Aprende'),
          NavigationDestination(
              icon: Icon(Icons.location_on_outlined), label: 'Centros'),
        ],
      ),
    );
  }
}

class AppBarTitle extends StatelessWidget {
  const AppBarTitle(this.title, {super.key, this.icon});
  final String title;
  final IconData? icon;
  @override
  Widget build(BuildContext context) => Container(
        width: double.infinity,
        padding: const EdgeInsets.all(14),
        color: appPrimary,
        child: Row(children: [
          if (icon != null) Icon(icon, color: Colors.white, size: 18),
          if (icon != null) const SizedBox(width: 8),
          Expanded(
              child: Text(title,
                  style: const TextStyle(
                      color: Colors.white, fontWeight: FontWeight.w700))),
        ]),
      );
}

class HomeScreen extends StatelessWidget {
  const HomeScreen({super.key, required this.onOpen});
  final ValueChanged<int> onOpen;
  @override
  Widget build(BuildContext context) => Column(children: [
        const AppBarTitle('Salud Íntima Bolivia', icon: Icons.lock),
        Expanded(
            child: ListView(padding: const EdgeInsets.all(16), children: [
          const InfoCard(
              title: 'Bienvenido/a',
              body: 'Tu salud sexual, sin juicios. Anonimo y seguro.',
              icon: Icons.waving_hand_outlined),
          const SizedBox(height: 14),
          GridView.count(
              crossAxisCount: 2,
              childAspectRatio: 1.12,
              shrinkWrap: true,
              physics: const NeverScrollableScrollPhysics(),
              mainAxisSpacing: 12,
              crossAxisSpacing: 12,
              children: [
                HomeTile(
                    label: 'Chatbot',
                    icon: Icons.chat_bubble_outline,
                    onTap: () => onOpen(1)),
                HomeTile(
                    label: 'Diagnostico',
                    icon: Icons.camera_alt,
                    onTap: () => onOpen(2)),
                HomeTile(
                    label: 'Aprende',
                    icon: Icons.menu_book_outlined,
                    onTap: () => onOpen(3)),
                HomeTile(
                    label: 'Centros Salud',
                    icon: Icons.location_on,
                    onTap: () => onOpen(4)),
              ]),
          const SizedBox(height: 14),
          const WarningBox(
              text:
                  'Consejo del dia: el uso correcto del preservativo reduce el riesgo de ITS.'),
        ])),
      ]);
}

class ChatScreen extends StatefulWidget {
  const ChatScreen({super.key, required this.api});
  final ApiClient api;
  @override
  State<ChatScreen> createState() => _ChatScreenState();
}

class _ChatScreenState extends State<ChatScreen> {
  final controller = TextEditingController();
  final messages = <ChatMessage>[
    const ChatMessage(
        text:
            'Hola, soy tu asistente de salud sexual. ¿Como puedo ayudarte hoy?\n\nNo reemplazo un diagnostico medico.',
        fromBot: true)
  ];
  bool loading = false;
  @override
  Widget build(BuildContext context) => Column(children: [
        const AppBarTitle('Chatbot', icon: Icons.chat_bubble),
        Expanded(
            child: ListView.builder(
                padding: const EdgeInsets.all(12),
                itemCount: messages.length,
                itemBuilder: (_, i) => MessageBubble(message: messages[i]))),
        Padding(
            padding: const EdgeInsets.all(12),
            child: Row(children: [
              Expanded(
                  child: TextField(
                      controller: controller,
                      decoration: const InputDecoration(
                          hintText: 'Escribe un mensaje...',
                          filled: true,
                          border: OutlineInputBorder(
                              borderRadius:
                                  BorderRadius.all(Radius.circular(18)),
                              borderSide: BorderSide.none)))),
              IconButton.filled(
                  onPressed: loading ? null : send,
                  icon: const Icon(Icons.send)),
            ])),
      ]);
  Future<void> send() async {
    final text = controller.text.trim();
    if (text.isEmpty) return;
    setState(() {
      controller.clear();
      messages.add(ChatMessage(text: text, fromBot: false));
      loading = true;
    });
    try {
      final answer = await widget.api.askChat(text);
      setState(() => messages.add(ChatMessage(text: answer, fromBot: true)));
    } catch (_) {
      setState(() => messages.add(const ChatMessage(
          text: 'No pude conectar con el servidor.', fromBot: true)));
    } finally {
      setState(() => loading = false);
    }
  }
}

class ImageDiagnosisScreen extends StatefulWidget {
  const ImageDiagnosisScreen({super.key, required this.api});
  final ApiClient api;
  @override
  State<ImageDiagnosisScreen> createState() => _ImageDiagnosisScreenState();
}

class _ImageDiagnosisScreenState extends State<ImageDiagnosisScreen> {
  XFile? image;
  bool loading = false;
  bool consent = false;
  LearningAudience audience = LearningAudience.women;

  @override
  Widget build(BuildContext context) {
    return Column(children: [
      const AppBarTitle('Diagnostico por Imagen', icon: Icons.camera_alt),
      Expanded(
          child: ListView(padding: const EdgeInsets.all(16), children: [
        const Text('Toma una foto o selecciona una imagen de tu galeria',
            textAlign: TextAlign.center),
        const SizedBox(height: 14),
        SegmentedButton<LearningAudience>(
          segments: const [
            ButtonSegment(
                value: LearningAudience.women,
                icon: Icon(Icons.woman),
                label: Text('Mujer')),
            ButtonSegment(
                value: LearningAudience.men,
                icon: Icon(Icons.man),
                label: Text('Varon')),
          ],
          selected: {audience},
          onSelectionChanged: (value) => setState(() => audience = value.first),
        ),
        const SizedBox(height: 14),
        Container(
            height: 170,
            clipBehavior: Clip.antiAlias,
            decoration: BoxDecoration(
                border: Border.all(color: Colors.blueGrey),
                borderRadius: BorderRadius.circular(8),
                color: Colors.white),
            child: image == null
                ? const Center(child: Text('Area de vista previa'))
                : Image.file(
                    File(image!.path),
                    width: double.infinity,
                    height: double.infinity,
                    fit: BoxFit.cover,
                  )),
        const SizedBox(height: 14),
        CheckboxListTile(
          value: consent,
          onChanged: (value) => setState(() => consent = value ?? false),
          title:
              const Text('Acepto enviar esta imagen para analisis preliminar'),
          subtitle: const Text(
              'La herramienta orienta, no diagnostica. Evita incluir rostro o datos personales.'),
          controlAffinity: ListTileControlAffinity.leading,
          contentPadding: EdgeInsets.zero,
        ),
        const SizedBox(height: 8),
        Row(children: [
          Expanded(
              child: FilledButton.tonalIcon(
                  onPressed: () => pick(ImageSource.camera),
                  icon: const Icon(Icons.camera_alt),
                  label: const Text('Camara'))),
          const SizedBox(width: 12),
          Expanded(
              child: FilledButton.tonalIcon(
                  onPressed: () => pick(ImageSource.gallery),
                  icon: const Icon(Icons.photo),
                  label: const Text('Galeria'))),
        ]),
        const SizedBox(height: 12),
        FilledButton.icon(
            onPressed: image == null || loading || !consent ? null : analyze,
            icon: const Icon(Icons.search),
            label: Text(loading ? 'ANALIZANDO...' : 'ANALIZAR IMAGEN')),
        const SizedBox(height: 14),
        const WarningBox(
            text:
                'Esta herramienta NO reemplaza una consulta medica profesional.'),
      ])),
    ]);
  }

  Future<void> pick(ImageSource source) async {
    final picked = await ImagePicker()
        .pickImage(source: source, imageQuality: 70, maxWidth: 1200);
    if (picked != null) setState(() => image = picked);
  }

  Future<void> analyze() async {
    setState(() => loading = true);
    try {
      final result = await widget.api.analyzeImage(
        image!,
        audience: audience,
        consent: consent,
      );
      if (!mounted) return;
      Navigator.of(context).push(
          MaterialPageRoute(builder: (_) => ResultScreen(result: result)));
    } catch (_) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(
          content: Text(
              'No se pudo analizar la imagen. Verifica que el backend este encendido.')));
    } finally {
      if (mounted) setState(() => loading = false);
    }
  }
}

class ResultScreen extends StatelessWidget {
  const ResultScreen({super.key, required this.result});
  final Map<String, dynamic> result;

  String? get detectedCondition {
    for (final key in [
      'detected_condition',
      'predicted_condition',
      'predicted_class',
      'disease',
      'condition',
      'label'
    ]) {
      final value = result[key];
      if (value is String && value.trim().isNotEmpty) {
        return _formatCondition(value);
      }
    }
    return null;
  }

  String _formatCondition(String value) {
    return value
        .replaceAll('_', ' ')
        .split(' ')
        .where((word) => word.isNotEmpty)
        .map((word) => '${word[0].toUpperCase()}${word.substring(1)}')
        .join(' ');
  }

  @override
  Widget build(BuildContext context) {
    final recommendations =
        (result['recommendations'] as List<dynamic>?)?.cast<String>() ??
            const <String>[];
    final condition = detectedCondition;
    return Scaffold(
        body: SafeArea(
            child: Column(children: [
      const AppBarTitle('Resultado Preliminar', icon: Icons.bar_chart),
      Expanded(
          child: ListView(padding: const EdgeInsets.all(16), children: [
        if (condition != null) ...[
          InfoCard(
              title: 'Posible condicion detectada',
              body: condition,
              icon: Icons.health_and_safety),
          const SizedBox(height: 12),
        ],
        WarningBox(
            text: result['risk_level']?.toString() ?? 'Resultado preliminar'),
        const SizedBox(height: 12),
        if (recommendations.isNotEmpty) ...[
          const Text('Recomendaciones',
              style: TextStyle(fontSize: 18, fontWeight: FontWeight.w800)),
          const SizedBox(height: 8),
          ...recommendations.map((text) => Padding(
              padding: const EdgeInsets.only(bottom: 8),
              child:
                  Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
                const Icon(Icons.check_circle_outline,
                    size: 18, color: appSuccess),
                const SizedBox(width: 8),
                Expanded(child: Text(text)),
              ]))),
          const SizedBox(height: 8),
        ],
        const SizedBox(height: 12),
        const WarningBox(
            text:
                'Esto NO es un diagnostico medico. Acude a un centro de salud cercano.'),
        const SizedBox(height: 12),
        FilledButton.icon(
            onPressed: () {},
            icon: const Icon(Icons.location_on),
            label: const Text('Ver centros cercanos')),
      ])),
    ])));
  }
}

enum LearningAudience { women, men }

class DiseaseInfo {
  const DiseaseInfo({
    required this.title,
    required this.status,
    required this.summary,
    required this.imageLabel,
    required this.icon,
    required this.color,
    required this.whatIsIt,
    required this.womenInfo,
    required this.menInfo,
    required this.transmission,
    required this.prevention,
    required this.testingTreatment,
    required this.whenToGo,
    this.womenOnly = false,
    this.menOnly = false,
  });

  final String title;
  final String status;
  final String summary;
  final String imageLabel;
  final IconData icon;
  final Color color;
  final String whatIsIt;
  final String womenInfo;
  final String menInfo;
  final String transmission;
  final String prevention;
  final String testingTreatment;
  final String whenToGo;
  final bool womenOnly;
  final bool menOnly;

  String get typeLabel => status.split(',').first.trim();

  String get stateLabel {
    final parts = status.split(',');
    if (parts.length < 2) return status.trim();
    return parts.sublist(1).join(',').trim();
  }
}

class LearningScreen extends StatefulWidget {
  const LearningScreen({super.key});

  @override
  State<LearningScreen> createState() => _LearningScreenState();
}

class _LearningScreenState extends State<LearningScreen> {
  LearningAudience audience = LearningAudience.women;

  List<DiseaseInfo> get filteredDiseases {
    return diseaseCatalog.where((disease) {
      return switch (audience) {
        LearningAudience.women => !disease.menOnly,
        LearningAudience.men => !disease.womenOnly,
      };
    }).toList();
  }

  @override
  Widget build(BuildContext context) {
    final diseases = filteredDiseases;
    return Column(children: [
      const AppBarTitle('Centro de Aprendizaje', icon: Icons.menu_book),
      Expanded(
          child: ListView(padding: const EdgeInsets.all(16), children: [
        SegmentedButton<LearningAudience>(
          segments: const [
            ButtonSegment(
                value: LearningAudience.women,
                icon: Icon(Icons.woman),
                label: Text('Mujeres')),
            ButtonSegment(
                value: LearningAudience.men,
                icon: Icon(Icons.man),
                label: Text('Varones')),
          ],
          selected: {audience},
          onSelectionChanged: (value) => setState(() => audience = value.first),
        ),
        const SizedBox(height: 12),
        LearningNotice(
          count: diseases.length,
          audience: audience == LearningAudience.women ? 'mujeres' : 'varones',
        ),
        const SizedBox(height: 12),
        ...diseases.map(
            (disease) => DiseaseTile(disease: disease, audience: audience)),
      ]))
    ]);
  }
}

class DiseaseTile extends StatelessWidget {
  const DiseaseTile({super.key, required this.disease, required this.audience});

  final DiseaseInfo disease;
  final LearningAudience audience;

  @override
  Widget build(BuildContext context) {
    return Card(
        margin: const EdgeInsets.only(bottom: 10),
        child: InkWell(
            borderRadius: BorderRadius.circular(8),
            onTap: () => Navigator.push(
                context,
                MaterialPageRoute(
                    builder: (_) => DiseaseDetailScreen(
                        disease: disease, audience: audience))),
            child: Padding(
                padding: const EdgeInsets.all(12),
                child: Row(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      DiseaseImage(disease: disease, size: 64),
                      const SizedBox(width: 12),
                      Expanded(
                          child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                            Text(disease.title,
                                style: const TextStyle(
                                    fontSize: 17, fontWeight: FontWeight.w800)),
                            const SizedBox(height: 6),
                            Wrap(spacing: 6, runSpacing: 6, children: [
                              DiseaseChip(
                                  label: disease.typeLabel,
                                  color: disease.color,
                                  filled: true),
                              DiseaseChip(
                                  label: disease.stateLabel,
                                  color: disease.color,
                                  filled: false),
                            ]),
                            const SizedBox(height: 6),
                            Text(disease.summary, maxLines: 2),
                          ])),
                      const Icon(Icons.chevron_right)
                    ]))));
  }
}

class DiseaseDetailScreen extends StatelessWidget {
  const DiseaseDetailScreen(
      {super.key, required this.disease, required this.audience});

  final DiseaseInfo disease;
  final LearningAudience audience;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
        body: SafeArea(
            child: Column(children: [
      AppBarTitle(disease.title, icon: disease.icon),
      Expanded(
          child: ListView(padding: const EdgeInsets.all(16), children: [
        DiseaseHero(disease: disease),
        const SizedBox(height: 12),
        DiseaseSection(
            title: 'Que es', icon: Icons.info_outline, text: disease.whatIsIt),
        DiseaseSection(
            title: audience == LearningAudience.women
                ? 'Sintomas en mujeres'
                : 'Sintomas en varones',
            icon: audience == LearningAudience.women ? Icons.woman : Icons.man,
            text: audience == LearningAudience.women
                ? disease.womenInfo
                : disease.menInfo),
        DiseaseSection(
            title: 'Como se transmite',
            icon: Icons.sync_alt,
            text: disease.transmission),
        DiseaseSection(
            title: 'Prevencion',
            icon: Icons.health_and_safety,
            text: disease.prevention),
        DiseaseSection(
            title: 'Pruebas y tratamiento',
            icon: Icons.science,
            text: disease.testingTreatment),
        DiseaseSection(
            title: 'Cuando acudir a un centro',
            icon: Icons.local_hospital,
            text: disease.whenToGo),
        const SizedBox(height: 12),
        ClinicalImagesButton(disease: disease),
        const SizedBox(height: 12),
        const EducationVideosBlock(),
        const SizedBox(height: 12),
        const SourceBox(),
      ]))
    ])));
  }
}

class DiseaseHero extends StatelessWidget {
  const DiseaseHero({super.key, required this.disease});

  final DiseaseInfo disease;

  @override
  Widget build(BuildContext context) {
    return Container(
        padding: const EdgeInsets.all(14),
        decoration: BoxDecoration(
            color: Colors.white,
            borderRadius: BorderRadius.circular(8),
            boxShadow: const [
              BoxShadow(
                  blurRadius: 4, color: Color(0x18000000), offset: Offset(0, 2))
            ]),
        child: Row(children: [
          DiseaseImage(disease: disease, size: 112),
          const SizedBox(width: 14),
          Expanded(
              child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                Wrap(spacing: 6, runSpacing: 6, children: [
                  DiseaseChip(
                      label: disease.typeLabel,
                      color: disease.color,
                      filled: true),
                  DiseaseChip(
                      label: disease.stateLabel,
                      color: disease.color,
                      filled: false),
                ]),
                const SizedBox(height: 8),
                Text(disease.imageLabel,
                    style: const TextStyle(fontWeight: FontWeight.w600)),
                const SizedBox(height: 6),
                Text(disease.summary)
              ]))
        ]));
  }
}

class LearningNotice extends StatelessWidget {
  const LearningNotice(
      {super.key, required this.count, required this.audience});

  final int count;
  final String audience;

  @override
  Widget build(BuildContext context) {
    return Container(
        padding: const EdgeInsets.all(12),
        decoration: BoxDecoration(
            color: appSurfaceTint,
            borderRadius: BorderRadius.circular(8),
            border: Border.all(color: appBorder)),
        child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
          const Icon(Icons.info_outline, color: appPrimary),
          const SizedBox(width: 10),
          Expanded(
              child: Text(
                  '$count temas para $audience. Informacion educativa; no reemplaza una consulta medica.',
                  style: const TextStyle(fontWeight: FontWeight.w600)))
        ]));
  }
}

class DiseaseChip extends StatelessWidget {
  const DiseaseChip(
      {super.key,
      required this.label,
      required this.color,
      required this.filled});

  final String label;
  final Color color;
  final bool filled;

  @override
  Widget build(BuildContext context) {
    return Container(
        padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
        decoration: BoxDecoration(
            color: filled ? color.withValues(alpha: 0.14) : Colors.white,
            borderRadius: BorderRadius.circular(8),
            border: Border.all(color: color.withValues(alpha: 0.42))),
        child: Text(label,
            style: TextStyle(
                color: color, fontSize: 12, fontWeight: FontWeight.w800)));
  }
}

class DiseaseImage extends StatelessWidget {
  const DiseaseImage({super.key, required this.disease, required this.size});

  final DiseaseInfo disease;
  final double size;

  @override
  Widget build(BuildContext context) {
    return Container(
        width: size,
        height: size,
        decoration: BoxDecoration(
            color: disease.color.withValues(alpha: 0.14),
            borderRadius: BorderRadius.circular(8),
            border: Border.all(color: disease.color.withValues(alpha: 0.35))),
        child: Stack(alignment: Alignment.center, children: [
          Icon(disease.icon, size: size * 0.42, color: disease.color),
          Positioned(
              right: 8,
              bottom: 8,
              child: Icon(Icons.medical_information,
                  size: size * 0.22,
                  color: disease.color.withValues(alpha: 0.8)))
        ]));
  }
}

class DiseaseSection extends StatelessWidget {
  const DiseaseSection(
      {super.key, required this.title, required this.icon, required this.text});

  final String title;
  final IconData icon;
  final String text;

  @override
  Widget build(BuildContext context) {
    return InfoCard(title: title, body: text, icon: icon);
  }
}

class ClinicalImagesButton extends StatelessWidget {
  const ClinicalImagesButton({super.key, required this.disease});

  final DiseaseInfo disease;

  @override
  Widget build(BuildContext context) {
    return OutlinedButton.icon(
        onPressed: () => showDialog<void>(
            context: context,
            builder: (context) => AlertDialog(
                  title: const Text('Imagenes clinicas'),
                  content: Text(
                      'En produccion, aqui se mostraran imagenes clinicas revisadas por personal medico sobre ${disease.title}. Deben tener advertencia porque pueden ser sensibles.'),
                  actions: [
                    TextButton(
                        onPressed: () => Navigator.pop(context),
                        child: const Text('Entendido'))
                  ],
                )),
        icon: const Icon(Icons.image_search),
        label: const Text('Ver imagenes clinicas'));
  }
}

class EducationVideosBlock extends StatelessWidget {
  const EducationVideosBlock({super.key});

  @override
  Widget build(BuildContext context) {
    const videos = [
      ('Que es una ITS', Icons.play_circle),
      ('Como usar preservativo', Icons.play_circle),
      ('Cuando hacerse prueba', Icons.play_circle),
      ('Mitos sobre VIH', Icons.play_circle),
      ('Vacuna VPH', Icons.play_circle),
    ];
    return Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
      const Text('Videos educativos',
          style: TextStyle(fontSize: 18, fontWeight: FontWeight.w800)),
      const SizedBox(height: 8),
      SizedBox(
          height: 92,
          child: ListView.separated(
              scrollDirection: Axis.horizontal,
              itemCount: videos.length,
              separatorBuilder: (_, __) => const SizedBox(width: 10),
              itemBuilder: (context, index) {
                final video = videos[index];
                return Container(
                    width: 150,
                    padding: const EdgeInsets.all(10),
                    decoration: BoxDecoration(
                        color: appPrimary,
                        borderRadius: BorderRadius.circular(8)),
                    child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        mainAxisAlignment: MainAxisAlignment.spaceBetween,
                        children: [
                          Icon(video.$2, color: Colors.white),
                          Text(video.$1,
                              maxLines: 2,
                              style: const TextStyle(
                                  color: Colors.white,
                                  fontWeight: FontWeight.w700))
                        ]));
              }))
    ]);
  }
}

class SourceBox extends StatelessWidget {
  const SourceBox({super.key});

  @override
  Widget build(BuildContext context) {
    return Container(
        padding: const EdgeInsets.all(12),
        decoration: BoxDecoration(
            color: appBackground,
            borderRadius: BorderRadius.circular(8),
            border: Border.all(color: appBorder)),
        child: const Text(
            'Fuentes para produccion: OMS, CDC, Ministerio de Salud y guias locales. Contenido pendiente de revision medica.',
            style: TextStyle(fontWeight: FontWeight.w600)));
  }
}

const diseaseCatalog = <DiseaseInfo>[
  DiseaseInfo(
    title: 'Chancroide',
    status: 'Bacteriana, tratable',
    summary:
        'Puede causar ulceras genitales dolorosas e inflamacion en la ingle.',
    imageLabel: 'Ilustracion educativa de ulcera genital',
    icon: Icons.healing,
    color: Color(0xFFD65A31),
    whatIsIt:
        'Infeccion bacteriana que produce llagas o ulceras en genitales. Requiere evaluacion medica porque puede confundirse con herpes o sifilis.',
    womenInfo:
        'Puede causar llagas dolorosas en vulva, vagina o cuello uterino; a veces hay dolor al orinar o dolor durante relaciones sexuales.',
    menInfo:
        'Puede causar una o varias llagas dolorosas en pene, escroto o zona inguinal, con ganglios inflamados.',
    transmission:
        'Se transmite por contacto sexual directo con una ulcera infectada.',
    prevention:
        'Usar preservativo, evitar contacto sexual si hay llagas y acudir a prueba ante cualquier lesion.',
    testingTreatment:
        'El personal de salud evalua la lesion y puede indicar antibioticos. Las parejas tambien deben recibir orientacion.',
    whenToGo:
        'Acude pronto si aparece una llaga genital dolorosa o inflamacion en la ingle.',
  ),
  DiseaseInfo(
    title: 'Clamidia',
    status: 'Bacteriana, curable',
    summary:
        'Frecuente y muchas veces sin sintomas; puede afectar fertilidad si no se trata.',
    imageLabel: 'Ilustracion de prueba de laboratorio',
    icon: Icons.biotech,
    color: Color(0xFF2E7D6B),
    whatIsIt:
        'Infeccion bacteriana comun. Puede estar presente sin molestias y aun asi transmitirse.',
    womenInfo:
        'Puede causar flujo vaginal anormal, dolor pelvico, sangrado entre periodos o ardor al orinar; tambien puede no dar sintomas.',
    menInfo:
        'Puede causar secrecion por el pene, ardor al orinar o dolor testicular; tambien puede no dar sintomas.',
    transmission:
        'Se transmite por sexo vaginal, anal u oral sin proteccion con una persona infectada.',
    prevention:
        'Preservativo, pruebas periodicas y tratamiento de parejas para evitar reinfeccion.',
    testingTreatment:
        'Se detecta con prueba de laboratorio y se trata con antibioticos indicados por personal de salud.',
    whenToGo:
        'Hazte prueba si tuviste exposicion de riesgo, nueva pareja o sintomas urinarios/genitales.',
  ),
  DiseaseInfo(
    title: 'Donovanosis',
    status: 'Bacteriana, tratable',
    summary:
        'Produce ulceras genitales progresivas; requiere tratamiento medico.',
    imageLabel: 'Ilustracion educativa de consulta por lesion',
    icon: Icons.local_hospital,
    color: Color(0xFF8E5EA2),
    whatIsIt:
        'Infeccion bacteriana poco frecuente que puede causar ulceras genitales que crecen lentamente.',
    womenInfo:
        'Puede aparecer como lesiones o ulceras en vulva, vagina, cuello uterino o region perianal.',
    menInfo:
        'Puede aparecer como lesiones o ulceras en pene, escroto o zona perianal.',
    transmission: 'Principalmente por contacto sexual con lesiones infectadas.',
    prevention:
        'Preservativo, evitar contacto con lesiones y consulta temprana.',
    testingTreatment:
        'Puede requerir evaluacion de la lesion y antibioticos por varias semanas.',
    whenToGo:
        'Acude si una ulcera genital no duele mucho pero crece, sangra o no cicatriza.',
  ),
  DiseaseInfo(
    title: 'EPI (Enfermedad Pelvica Inflamatoria)',
    status: 'Exclusivo en mujeres',
    summary:
        'Complicacion de infecciones como clamidia o gonorrea; puede causar dolor pelvico.',
    imageLabel: 'Ilustracion de salud pelvica',
    icon: Icons.woman,
    color: Color(0xFFC44E7A),
    womenOnly: true,
    whatIsIt:
        'Inflamacion de organos reproductivos internos. Puede ocurrir cuando una ITS asciende desde vagina o cuello uterino.',
    womenInfo:
        'Dolor bajo vientre, fiebre, flujo con mal olor, dolor durante relaciones sexuales o sangrado irregular.',
    menInfo:
        'No aplica directamente en varones, pero ellos pueden transmitir infecciones que causan EPI en sus parejas.',
    transmission:
        'No es una ITS en si misma; suele ser complicacion de ITS no tratadas.',
    prevention:
        'Pruebas periodicas, preservativo y tratamiento temprano de clamidia/gonorrea.',
    testingTreatment:
        'Requiere atencion medica y antibioticos. En casos graves puede requerir hospitalizacion.',
    whenToGo:
        'Urgente si hay dolor pelvico fuerte, fiebre, embarazo o desmayo.',
  ),
  DiseaseInfo(
    title: 'Gonorrea',
    status: 'Bacteriana, curable',
    summary:
        'Puede afectar genitales, recto o garganta; requiere antibioticos adecuados.',
    imageLabel: 'Ilustracion de bacterias y prueba',
    icon: Icons.coronavirus,
    color: Color(0xFF1976D2),
    whatIsIt:
        'Infeccion bacteriana que puede causar secreciones, dolor al orinar o no presentar sintomas.',
    womenInfo:
        'Flujo vaginal, ardor al orinar, dolor pelvico o sangrado irregular; muchas veces es silenciosa.',
    menInfo:
        'Secrecion por el pene, ardor al orinar, dolor o inflamacion testicular.',
    transmission:
        'Sexo vaginal, anal u oral sin proteccion; tambien puede transmitirse durante el parto.',
    prevention:
        'Preservativo, pruebas si hay nuevas parejas y tratamiento de parejas.',
    testingTreatment:
        'Se confirma con pruebas y se trata con antibioticos especificos por resistencia bacteriana.',
    whenToGo:
        'Consulta si hay secrecion, ardor al orinar, dolor pelvico/testicular o exposicion de riesgo.',
  ),
  DiseaseInfo(
    title: 'Hepatitis B y C',
    status: 'Viral, prevenible/tratable',
    summary: 'Afecta el higado; hepatitis B tiene vacuna.',
    imageLabel: 'Ilustracion de higado y proteccion',
    icon: Icons.vaccines,
    color: Color(0xFFB88300),
    whatIsIt:
        'Infecciones virales que afectan el higado. Hepatitis B puede transmitirse sexualmente; hepatitis C se transmite sobre todo por sangre.',
    womenInfo:
        'Puede no dar sintomas. Algunas personas tienen cansancio, nausea, dolor abdominal u ojos amarillos.',
    menInfo:
        'Puede no dar sintomas. Algunas personas tienen cansancio, nausea, dolor abdominal u ojos amarillos.',
    transmission:
        'Hepatitis B: sexo sin proteccion, sangre y parto. Hepatitis C: principalmente sangre; el riesgo sexual aumenta con sangre o practicas de mayor riesgo.',
    prevention:
        'Vacuna contra hepatitis B, preservativo, no compartir agujas o objetos con sangre.',
    testingTreatment:
        'Se detecta con analisis de sangre. Hay tratamientos y seguimiento medico para proteger el higado.',
    whenToGo:
        'Hazte prueba si compartiste agujas, tuviste sexo de riesgo o no sabes si tienes vacuna de hepatitis B.',
  ),
  DiseaseInfo(
    title: 'Herpes genital / simple',
    status: 'Viral, controlable',
    summary:
        'Puede causar ampollas o llagas recurrentes; no siempre hay sintomas.',
    imageLabel: 'Ilustracion de brote y cuidado',
    icon: Icons.blur_circular,
    color: Color(0xFFE45756),
    whatIsIt:
        'Infeccion por virus herpes simple. Puede quedar latente y reactivarse con brotes.',
    womenInfo:
        'Ampollas, llagas, ardor, dolor al orinar o dolor vulvar; algunas personas no notan sintomas.',
    menInfo:
        'Ampollas o llagas en pene, escroto, ano o muslos; puede haber ardor u hormigueo antes del brote.',
    transmission:
        'Contacto piel con piel durante sexo vaginal, anal u oral, incluso sin lesiones visibles.',
    prevention:
        'Evitar sexo durante brotes, preservativo y tratamiento antiviral cuando corresponde.',
    testingTreatment:
        'No tiene cura definitiva, pero antivirales reducen brotes y transmision.',
    whenToGo:
        'Consulta si aparecen ampollas, llagas dolorosas o brotes repetidos.',
  ),
  DiseaseInfo(
    title: 'Linfogranuloma venereo (LGV)',
    status: 'Bacteriana, tratable',
    summary:
        'Tipo de clamidia que puede causar ganglios inflamados o sintomas rectales.',
    imageLabel: 'Ilustracion de ganglios y prueba',
    icon: Icons.hub,
    color: Color(0xFF00695C),
    whatIsIt:
        'Infeccion causada por ciertos tipos de clamidia. Puede iniciar con lesion pequena y luego inflamacion dolorosa.',
    womenInfo:
        'Puede causar lesion genital, dolor pelvico o sintomas rectales si hubo exposicion anal.',
    menInfo:
        'Puede causar lesion genital, ganglios inflamados en la ingle o dolor/secrecion rectal.',
    transmission:
        'Sexo vaginal, anal u oral con contacto de mucosas infectadas.',
    prevention:
        'Preservativo, pruebas y consulta temprana si hay dolor rectal o ganglios.',
    testingTreatment:
        'Requiere prueba y antibioticos por el tiempo indicado por personal de salud.',
    whenToGo:
        'Acude si hay dolor rectal, secrecion, sangrado o ganglios dolorosos en la ingle.',
  ),
  DiseaseInfo(
    title: 'Micosis (Candidiasis vaginal)',
    status: 'Especifica en mujeres',
    summary: 'No siempre es ITS; causa picazon, ardor y flujo espeso.',
    imageLabel: 'Ilustracion de equilibrio vaginal',
    icon: Icons.spa,
    color: Color(0xFF7B8F2A),
    womenOnly: true,
    whatIsIt:
        'Crecimiento excesivo de hongos tipo Candida. Puede relacionarse con antibioticos, diabetes, embarazo o irritacion.',
    womenInfo:
        'Picazon, ardor, enrojecimiento, dolor al orinar o flujo blanco espeso sin mal olor fuerte.',
    menInfo:
        'No aplica como candidiasis vaginal. En varones puede existir balanitis por Candida.',
    transmission:
        'No siempre se transmite sexualmente; puede empeorar por irritacion o cambios del microbioma.',
    prevention:
        'Evitar duchas vaginales, ropa muy ajustada prolongada y automedicacion repetida.',
    testingTreatment:
        'Se trata con antifungicos cuando el diagnostico es correcto. Si se repite, requiere evaluacion.',
    whenToGo:
        'Consulta si es la primera vez, estas embarazada, hay mal olor fuerte, fiebre o dolor pelvico.',
  ),
  DiseaseInfo(
    title: 'Balanitis (Candida en hombres)',
    status: 'Especifica en varones',
    summary:
        'Inflamacion del glande; puede causar picazon, enrojecimiento y secrecion.',
    imageLabel: 'Ilustracion de cuidado genital masculino',
    icon: Icons.man,
    color: Color(0xFF6A7FDB),
    menOnly: true,
    whatIsIt:
        'Inflamacion del glande. Puede deberse a hongos, irritacion, higiene inadecuada, diabetes u otras infecciones.',
    womenInfo:
        'No aplica directamente. En parejas mujeres puede coexistir candidiasis u otra infeccion que requiere evaluacion.',
    menInfo:
        'Enrojecimiento, picazon, dolor, mal olor, placas blanquecinas o molestias al orinar.',
    transmission:
        'No siempre es ITS; puede relacionarse con Candida, irritantes o condiciones de salud.',
    prevention:
        'Higiene suave, secado adecuado, preservativo si hay sintomas y evitar jabones irritantes.',
    testingTreatment:
        'El tratamiento depende de la causa: antifungicos, antibioticos u otras medidas indicadas por personal de salud.',
    whenToGo:
        'Consulta si hay dolor, secrecion, heridas, fiebre o si se repite.',
  ),
  DiseaseInfo(
    title: 'Molusco contagioso',
    status: 'Viral, tratable',
    summary:
        'Pequenas lesiones perladas en piel; puede transmitirse por contacto cercano.',
    imageLabel: 'Ilustracion de lesiones en piel',
    icon: Icons.grain,
    color: Color(0xFF4C78A8),
    whatIsIt:
        'Infeccion viral de la piel que causa pequenas bolitas firmes, a veces con hundimiento central.',
    womenInfo: 'Puede aparecer en vulva, muslos, abdomen bajo o zona perianal.',
    menInfo:
        'Puede aparecer en pene, escroto, muslos, abdomen bajo o zona perianal.',
    transmission:
        'Contacto piel con piel, sexo, toallas u objetos contaminados.',
    prevention:
        'No rascar, cubrir lesiones, evitar compartir toallas y evitar contacto sexual hasta evaluar.',
    testingTreatment:
        'A veces desaparece solo; puede tratarse con procedimientos dermatologicos.',
    whenToGo:
        'Consulta si hay lesiones genitales nuevas, muchas lesiones o picazon intensa.',
  ),
  DiseaseInfo(
    title: 'Pediculosis pubica (Ladillas)',
    status: 'Parasitaria, tratable',
    summary: 'Piojos en vello pubico; causa picazon intensa.',
    imageLabel: 'Ilustracion de parasito y tratamiento',
    icon: Icons.bug_report,
    color: Color(0xFF795548),
    whatIsIt:
        'Infestacion por piojos que viven en vello pubico u otras zonas con vello grueso.',
    womenInfo:
        'Picazon pubica, irritacion, pequenas manchas o presencia de liendres.',
    menInfo:
        'Picazon pubica, irritacion, pequenas manchas o presencia de liendres.',
    transmission:
        'Contacto sexual o contacto cercano; tambien por ropa de cama o toallas en algunos casos.',
    prevention:
        'Evitar contacto hasta tratar, lavar ropa y sabanas con agua caliente.',
    testingTreatment:
        'Se trata con productos pediculicidas indicados y limpieza de ropa/sabanas.',
    whenToGo:
        'Consulta si hay infeccion en piel, embarazo, menores afectados o si no mejora.',
  ),
  DiseaseInfo(
    title: 'Sarna (Escabiosis)',
    status: 'Parasitaria, tratable',
    summary:
        'Picazon intensa por acaros; puede transmitirse por contacto piel con piel.',
    imageLabel: 'Ilustracion de piel y picazon',
    icon: Icons.pan_tool_alt,
    color: Color(0xFF8D6E63),
    whatIsIt:
        'Infestacion por acaros que producen picazon intensa, sobre todo de noche.',
    womenInfo:
        'Picazon, granitos o surcos en genitales, manos, munecas, axilas, cintura o senos.',
    menInfo:
        'Picazon, granitos o surcos en genitales, manos, munecas, axilas o cintura.',
    transmission:
        'Contacto piel con piel prolongado, incluido contacto sexual; tambien ropa de cama en algunos casos.',
    prevention:
        'Tratar contactos cercanos, lavar ropa y sabanas, evitar contacto hasta terminar tratamiento.',
    testingTreatment:
        'Se trata con medicamentos topicos u orales segun indicacion medica.',
    whenToGo:
        'Consulta si la picazon es intensa, hay lesiones infectadas o varias personas tienen sintomas.',
  ),
  DiseaseInfo(
    title: 'Sifilis',
    status: 'Bacteriana, curable',
    summary:
        'Puede iniciar con llaga indolora y avanzar por etapas si no se trata.',
    imageLabel: 'Ilustracion de etapas y prueba',
    icon: Icons.timeline,
    color: Color(0xFFC62828),
    whatIsIt:
        'Infeccion bacteriana que puede afectar varios organos si no se trata.',
    womenInfo:
        'Puede causar llaga indolora en vulva, vagina, cuello uterino, boca o ano; luego erupciones o sintomas generales.',
    menInfo:
        'Puede causar llaga indolora en pene, ano o boca; luego erupciones o sintomas generales.',
    transmission:
        'Contacto directo con una llaga de sifilis durante sexo vaginal, anal u oral; tambien en embarazo.',
    prevention: 'Preservativo, pruebas periodicas y tratamiento de parejas.',
    testingTreatment:
        'Se confirma con analisis de sangre y se trata con antibioticos, usualmente penicilina.',
    whenToGo:
        'Hazte prueba si tienes una llaga genital, erupcion en palmas/plantas o exposicion de riesgo.',
  ),
  DiseaseInfo(
    title: 'Tricomoniasis',
    status: 'Parasitaria, curable',
    summary:
        'Puede causar flujo, olor, picazon o ardor; a veces no da sintomas.',
    imageLabel: 'Ilustracion de prueba y tratamiento',
    icon: Icons.water_drop,
    color: Color(0xFF0097A7),
    womenOnly: true,
    whatIsIt:
        'ITS causada por un parasito. Es tratable con medicamento indicado por personal de salud.',
    womenInfo:
        'Flujo amarillo/verdoso o espumoso, mal olor, picazon, dolor al orinar o molestias durante relaciones sexuales.',
    menInfo:
        'Puede no dar sintomas; a veces ardor al orinar, irritacion o secrecion leve.',
    transmission: 'Contacto sexual genital con una persona infectada.',
    prevention:
        'Preservativo y tratamiento simultaneo de parejas para evitar reinfeccion.',
    testingTreatment:
        'Se diagnostica con prueba de laboratorio y se trata con antiparasitarios indicados.',
    whenToGo: 'Consulta si hay flujo con mal olor, picazon o ardor al orinar.',
  ),
  DiseaseInfo(
    title: 'Vaginosis bacteriana',
    status: 'Exclusivo en mujeres',
    summary:
        'Desequilibrio vaginal; puede causar olor fuerte y flujo grisaceo.',
    imageLabel: 'Ilustracion de microbioma vaginal',
    icon: Icons.balance,
    color: Color(0xFF546E7A),
    womenOnly: true,
    whatIsIt:
        'Desequilibrio de bacterias vaginales. No siempre es ITS, pero puede relacionarse con actividad sexual.',
    womenInfo:
        'Flujo fino blanco/gris, olor a pescado, ardor o picazon leve; a veces no hay sintomas.',
    menInfo: 'No aplica directamente en varones.',
    transmission:
        'No se considera una ITS clasica, pero el riesgo puede aumentar con nuevas parejas o duchas vaginales.',
    prevention:
        'Evitar duchas vaginales, usar preservativo y consultar si los sintomas se repiten.',
    testingTreatment:
        'Se trata con antibioticos cuando corresponde. No automedicarse.',
    whenToGo:
        'Consulta si hay mal olor, embarazo, dolor pelvico, fiebre o sintomas recurrentes.',
  ),
  DiseaseInfo(
    title: 'VIH / SIDA',
    status: 'Cronica, manejable',
    summary:
        'Con tratamiento, una persona puede vivir saludablemente y reducir transmision.',
    imageLabel: 'Ilustracion de prueba VIH y tratamiento',
    icon: Icons.shield,
    color: Color(0xFF3949AB),
    whatIsIt:
        'Virus que afecta el sistema inmunitario. SIDA es una etapa avanzada cuando no hay tratamiento.',
    womenInfo:
        'Al inicio puede parecer gripe o no dar sintomas. Tambien puede aumentar infecciones vaginales recurrentes si avanza.',
    menInfo:
        'Al inicio puede parecer gripe o no dar sintomas. Sin tratamiento puede debilitar defensas con el tiempo.',
    transmission:
        'Sangre, semen, fluidos vaginales/rectales y leche materna. No se transmite por abrazos, besos casuales o compartir comida.',
    prevention:
        'Preservativo, PrEP, PEP dentro de 72 horas tras exposicion, pruebas y tratamiento antirretroviral.',
    testingTreatment:
        'Se detecta con prueba de VIH. El tratamiento antirretroviral controla el virus.',
    whenToGo:
        'Hazte prueba si hubo sexo sin proteccion, ruptura de preservativo o exposicion a sangre.',
  ),
  DiseaseInfo(
    title: 'VPH (Virus del Papiloma Humano / Verrugas)',
    status: 'Viral, prevenible con vacuna',
    summary:
        'Puede causar verrugas genitales y algunos canceres; existe vacuna.',
    imageLabel: 'Ilustracion de vacuna y prevencion',
    icon: Icons.vaccines,
    color: Color(0xFF388E3C),
    whatIsIt:
        'Grupo de virus muy comun. Algunos tipos causan verrugas y otros se relacionan con cancer cervicouterino, anal, peneano u orofaringeo.',
    womenInfo:
        'Puede causar verrugas genitales o cambios en cuello uterino detectables con tamizaje.',
    menInfo:
        'Puede causar verrugas en pene, escroto, ano o garganta; algunos tipos se asocian a cancer.',
    transmission:
        'Contacto piel con piel durante actividad sexual, incluso sin penetracion.',
    prevention:
        'Vacuna contra VPH, preservativo y controles/tamizaje segun edad y recomendacion medica.',
    testingTreatment:
        'Las verrugas pueden tratarse. En mujeres, las pruebas de cuello uterino detectan cambios tempranos.',
    whenToGo:
        'Consulta si aparecen verrugas, lesiones o si necesitas orientacion sobre vacuna/tamizaje.',
  ),
];

class HealthCenterInfo {
  const HealthCenterInfo({
    required this.name,
    required this.address,
    required this.position,
    required this.distance,
    required this.rating,
    required this.openStatus,
    required this.services,
  });

  final String name;
  final String address;
  final LatLng position;
  final String distance;
  final String rating;
  final String openStatus;
  final List<String> services;
}

const healthCenters = <HealthCenterInfo>[
  HealthCenterInfo(
      name: 'Centro de Salud Maica Central',
      address: 'Av. La Maica Central, Cochabamba',
      position: LatLng(-17.4203, -66.1568),
      distance: '1.2 km',
      rating: '4.5',
      openStatus: 'Abierto',
      services: [
        'Pruebas VIH/Sifilis',
        'Consulta ginecologica',
        'Atencion confidencial'
      ]),
  HealthCenterInfo(
      name: 'Centro de Salud San Vicente',
      address: 'Av. America, Bajo Aranjuez',
      position: LatLng(-17.3821, -66.1614),
      distance: '2.8 km',
      rating: '4.2',
      openStatus: 'Abierto',
      services: ['Pruebas ITS', 'Consejeria', 'Atencion general']),
  HealthCenterInfo(
      name: 'Farmacia Central',
      address: 'Zona central, Cochabamba',
      position: LatLng(-17.3935, -66.1570),
      distance: '1.8 km',
      rating: '4.1',
      openStatus: 'Abierto',
      services: ['Orientacion', 'Preservativos', 'Derivacion a centros']),
];

class CentersScreen extends StatelessWidget {
  const CentersScreen({super.key});

  @override
  Widget build(BuildContext context) => Column(children: [
        const AppBarTitle('Centros de Salud', icon: Icons.location_on),
        Expanded(
            child: ListView(padding: const EdgeInsets.all(16), children: [
          const CentersMap(),
          const SizedBox(height: 12),
          const LearningNotice(count: 3, audience: 'centros cercanos'),
          const SizedBox(height: 12),
          ...healthCenters.map((center) => HealthCenterTile(center: center)),
        ]))
      ]);
}

class CentersMap extends StatelessWidget {
  const CentersMap({super.key});

  @override
  Widget build(BuildContext context) {
    return ClipRRect(
        borderRadius: BorderRadius.circular(8),
        child: SizedBox(
            height: 230,
            child: FlutterMap(
              options: const MapOptions(
                  initialCenter: LatLng(-17.3970, -66.1580), initialZoom: 13.2),
              children: [
                TileLayer(
                  urlTemplate: 'https://tile.openstreetmap.org/{z}/{x}/{y}.png',
                  userAgentPackageName: 'com.saludsexual.bolivia',
                ),
                MarkerLayer(
                    markers: healthCenters
                        .map((center) => Marker(
                            point: center.position,
                            width: 44,
                            height: 44,
                            child: Tooltip(
                                message: center.name,
                                child: Container(
                                    decoration: BoxDecoration(
                                        color: appSuccess,
                                        shape: BoxShape.circle,
                                        border: Border.all(
                                            color: Colors.white, width: 3),
                                        boxShadow: const [
                                          BoxShadow(
                                              blurRadius: 6,
                                              color: Color(0x33000000),
                                              offset: Offset(0, 2))
                                        ]),
                                    child: const Icon(Icons.local_hospital,
                                        color: Colors.white, size: 22)))))
                        .toList()),
                RichAttributionWidget(attributions: [
                  TextSourceAttribution('OpenStreetMap',
                      onTap: () {}, prependCopyright: true)
                ]),
              ],
            )));
  }
}

class HealthCenterTile extends StatelessWidget {
  const HealthCenterTile({super.key, required this.center});

  final HealthCenterInfo center;

  @override
  Widget build(BuildContext context) {
    return Card(
        margin: const EdgeInsets.only(bottom: 10),
        child: Padding(
            padding: const EdgeInsets.all(14),
            child:
                Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Container(
                    width: 42,
                    height: 42,
                    decoration: BoxDecoration(
                        color: appSuccess.withValues(alpha: 0.14),
                        borderRadius: BorderRadius.circular(8)),
                    child: const Icon(Icons.local_hospital, color: appSuccess)),
                const SizedBox(width: 10),
                Expanded(
                    child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                      Text(center.name,
                          style: const TextStyle(
                              fontSize: 17, fontWeight: FontWeight.w800)),
                      const SizedBox(height: 4),
                      Text(center.address),
                    ])),
              ]),
              const SizedBox(height: 10),
              Wrap(spacing: 6, runSpacing: 6, children: [
                DiseaseChip(
                    label: center.distance, color: appPrimary, filled: true),
                DiseaseChip(
                    label: center.openStatus, color: appSuccess, filled: true),
                DiseaseChip(
                    label: '${center.rating} estrellas',
                    color: const Color(0xFFB88300),
                    filled: false),
              ]),
              const SizedBox(height: 8),
              Text('Servicios: ${center.services.join(', ')}'),
              const SizedBox(height: 10),
              Row(children: [
                Expanded(
                    child: OutlinedButton.icon(
                        onPressed: () {},
                        icon: const Icon(Icons.directions),
                        label: const Text('Como llegar'))),
                const SizedBox(width: 8),
                Expanded(
                    child: FilledButton.icon(
                        onPressed: () {},
                        icon: const Icon(Icons.info_outline),
                        label: const Text('Detalles'))),
              ])
            ])));
  }
}

class ChatMessage {
  const ChatMessage({required this.text, required this.fromBot});
  final String text;
  final bool fromBot;
}

class MessageBubble extends StatelessWidget {
  const MessageBubble({super.key, required this.message});
  final ChatMessage message;
  @override
  Widget build(BuildContext context) => Align(
      alignment: message.fromBot ? Alignment.centerLeft : Alignment.centerRight,
      child: Container(
          constraints: const BoxConstraints(maxWidth: 290),
          margin: const EdgeInsets.symmetric(vertical: 6),
          padding: const EdgeInsets.all(12),
          decoration: BoxDecoration(
              color: message.fromBot ? Colors.white : appSurfaceTint,
              borderRadius: BorderRadius.circular(8),
              boxShadow: const [
                BoxShadow(
                    blurRadius: 4,
                    color: Color(0x22000000),
                    offset: Offset(0, 2))
              ]),
          child: Text(message.text)));
}

class HomeTile extends StatelessWidget {
  const HomeTile(
      {super.key,
      required this.label,
      required this.icon,
      required this.onTap});
  final String label;
  final IconData icon;
  final VoidCallback onTap;
  @override
  Widget build(BuildContext context) => Card(
      child: InkWell(
          borderRadius: BorderRadius.circular(8),
          onTap: onTap,
          child: Column(mainAxisAlignment: MainAxisAlignment.center, children: [
            Icon(icon, size: 34, color: appSecondary),
            const SizedBox(height: 8),
            Text(label,
                textAlign: TextAlign.center,
                style: const TextStyle(fontWeight: FontWeight.w700))
          ])));
}

class InfoCard extends StatelessWidget {
  const InfoCard(
      {super.key, required this.title, required this.body, required this.icon});
  final String title;
  final String body;
  final IconData icon;
  @override
  Widget build(BuildContext context) => Card(
      margin: const EdgeInsets.only(bottom: 10),
      child: Padding(
          padding: const EdgeInsets.all(14),
          child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Icon(icon, color: appSuccess),
            const SizedBox(width: 10),
            Expanded(
                child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                  Text(title,
                      style: const TextStyle(
                          fontSize: 18, fontWeight: FontWeight.w800)),
                  const SizedBox(height: 4),
                  Text(body)
                ]))
          ])));
}

class WarningBox extends StatelessWidget {
  const WarningBox({super.key, required this.text});
  final String text;
  @override
  Widget build(BuildContext context) => Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
          color: appNotice, borderRadius: BorderRadius.circular(8)),
      child: Text(text, style: const TextStyle(fontWeight: FontWeight.w600)));
}
